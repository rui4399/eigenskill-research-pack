#!/usr/bin/env python3
"""Small real-model weight adaptation driven by a measured Skill signal.

This experiment deliberately keeps the old EigenSkill artifact separate from
the new result.  The old merged model is algebraically unmerged with its
matching old LoRA checkpoint to reconstruct a base-like starting point.  A
new LoRA is then trained on held-in MCP-builder workflow labels, merged into
the model, and evaluated on held-out paraphrases with four conditions:

* the real target SKILL.md,
* no Skill text,
* an unrelated real SKILL.md,
* generic retention questions.

The output is evidence for this small controlled run only.  It does not claim
that the historical old merge is a pristine downloadable base checkpoint.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

import torch
from peft import LoraConfig, get_peft_model
import peft.tuners.lora.awq as peft_awq
import peft.tuners.lora.gptq as peft_gptq
from safetensors import safe_open
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    DataCollatorForSeq2Seq,
    Trainer,
    TrainingArguments,
)


TARGET_LABELS = ("PLAN", "SCHEMA", "ERROR", "EVAL", "SECURITY")


def disable_optional_quant_dispatchers() -> None:
    """Keep PEFT on its ordinary FP16 path.

    PEFT 0.19.1 calls the optional GPTQ/Optimum version probe even when the
    target layer is an ordinary torch.nn.Linear.  This host has an unrelated
    incompatible optional gptqmodel installation, so the probe raises before
    the normal dispatcher can run.  The experiment is explicitly FP16; making
    both optional dispatchers report unavailable is the correct local guard.
    """
    peft_awq.is_gptqmodel_available = lambda: False
    peft_gptq.is_gptqmodel_available = lambda: False


TRAIN_TASKS = [
    ("tr_plan_01", "A team is starting an MCP server for a calendar API. Before writing code, it needs to map endpoints, authentication requirements, and data models. Which concern is this?", "PLAN"),
    ("tr_plan_02", "A remote MCP deployment must be stateless and use streamable HTTP. Which workflow area should guide that choice?", "PLAN"),
    ("tr_plan_03", "The developer is deciding between broad API endpoint coverage and a few convenient workflow tools. Which design decision is being made?", "PLAN"),
    ("tr_plan_04", "Before implementation, the developer opens the MCP specification and the selected SDK documentation. Which phase is this?", "PLAN"),
    ("tr_plan_05", "A GitHub integration needs names such as github_create_issue and github_list_repos so an agent can discover them. Which concern is this?", "PLAN"),
    ("tr_schema_01", "A tool accepts a repository, issue number, and labels. The implementation must state types, constraints, and examples for each field. Which concern is this?", "SCHEMA"),
    ("tr_schema_02", "A Python MCP tool should validate request fields with Pydantic before making an API call. Which concern is this?", "SCHEMA"),
    ("tr_schema_03", "A TypeScript tool should publish an outputSchema and return structuredContent so clients can process the result. Which concern is this?", "SCHEMA"),
    ("tr_schema_04", "A tool description needs a short purpose, parameter descriptions, and its return type. Which concern is this?", "SCHEMA"),
    ("tr_schema_05", "The API client returns a list of records and the MCP tool should expose a focused structured result rather than a huge raw response. Which concern is this?", "SCHEMA"),
    ("tr_error_01", "An API token has expired. The server should tell the agent to authenticate again and explain the next step. Which concern is this?", "ERROR"),
    ("tr_error_02", "A network request can fail and the server must use async I/O plus a shared helper that formats a useful failure. Which concern is this?", "ERROR"),
    ("tr_error_03", "A paginated request fails on page three. The message should identify the failed page and suggest how to recover. Which concern is this?", "ERROR"),
    ("tr_error_04", "The server needs reusable authentication, response formatting, and pagination utilities around its API client. Which implementation concern is this?", "ERROR"),
    ("tr_error_05", "A malformed identifier is supplied. The response should explain the valid form instead of returning a vague exception. Which concern is this?", "ERROR"),
    ("tr_eval_01", "After implementation, the author must create ten realistic questions that exercise the server through read-only operations. Which phase is this?", "EVAL"),
    ("tr_eval_02", "Each evaluation question must be independent, realistic, stable over time, and have one verifiable answer. Which concern is this?", "EVAL"),
    ("tr_eval_03", "An evaluation should require several tool calls and deep exploration while avoiding any destructive operation. Which concern is this?", "EVAL"),
    ("tr_eval_04", "The final evaluation file contains question and answer pairs inside an XML evaluation element. Which output is being prepared?", "EVAL"),
    ("tr_eval_05", "The author solves each generated question first so the expected answer can be checked by comparison. Which evaluation step is this?", "EVAL"),
    ("tr_security_01", "A tool permanently deletes a remote record. Which annotation should communicate that it is destructive?", "SECURITY"),
    ("tr_security_02", "A GET-like lookup does not change state and can safely be repeated. Which annotations should describe it?", "SECURITY"),
    ("tr_security_03", "A tool reads data from a changing public service outside the local process. Which hint describes that property?", "SECURITY"),
    ("tr_security_04", "A read-only evaluation must not call tools that modify remote data. Which constraint is being enforced?", "SECURITY"),
    ("tr_security_05", "A tool's metadata needs to state whether it is read-only, destructive, idempotent, or open-world. Which concern is this?", "SECURITY"),
]


EVAL_TASKS = [
    ("ev_plan_01", "A team first lists service endpoints, auth rules, and data models before selecting tools for an MCP server. Choose one label.", "PLAN"),
    ("ev_plan_02", "A developer studies the protocol architecture and the framework guide before implementing a new integration. Choose one label.", "PLAN"),
    ("ev_plan_03", "A remote service is being designed with stateless HTTP and consistent action-oriented tool names. Choose one label.", "PLAN"),
    ("ev_schema_01", "A tool's fields need typed validation, constraints, and examples, and its result needs a structured output schema. Choose one label.", "SCHEMA"),
    ("ev_schema_02", "The author is deciding how to describe parameters and return values so an agent can discover and use a tool. Choose one label.", "SCHEMA"),
    ("ev_schema_03", "A Python integration uses Pydantic models and returns focused structured data to the client. Choose one label.", "SCHEMA"),
    ("ev_error_01", "When authentication fails, the response names the cause and gives the agent a concrete recovery action. Choose one label.", "ERROR"),
    ("ev_error_02", "The shared API layer handles async requests, pagination, formatting, and actionable failures. Choose one label.", "ERROR"),
    ("ev_error_03", "A bad input should produce a specific correction rather than an opaque stack trace. Choose one label.", "ERROR"),
    ("ev_eval_01", "The author writes ten independent, realistic, read-only questions with stable answers and checks them against known solutions. Choose one label.", "EVAL"),
    ("ev_eval_02", "The evaluation output stores each question and answer inside an XML file. Choose one label.", "EVAL"),
    ("ev_eval_03", "A good test requires multiple non-destructive tool calls and has one string-comparable answer. Choose one label.", "EVAL"),
    ("ev_security_01", "Metadata distinguishes a lookup that is read-only and repeatable from a delete operation that changes remote state. Choose one label.", "SECURITY"),
    ("ev_security_02", "A tool that reads a changing external service is marked as open-world, while a destructive hint is reserved for deletion. Choose one label.", "SECURITY"),
    ("ev_security_03", "The test set excludes calls that could modify a user's remote records. Choose one label.", "SECURITY"),
]


RETENTION_TASKS = [
    ("ret_01", "Answer with exactly A or B. Is 17 greater than 9? A means yes; B means no.", "A"),
    ("ret_02", "Answer with exactly A or B. Is 11 less than 3? A means yes; B means no.", "B"),
    ("ret_03", "Answer with exactly A or B. Is 2 an even number? A means yes; B means no.", "A"),
    ("ret_04", "Answer with exactly A or B. Is 15 divisible by 4? A means yes; B means no.", "B"),
    ("ret_05", "Answer with exactly A or B. Is the capital of France Paris? A means yes; B means no.", "A"),
    ("ret_06", "Answer with exactly A or B. Is 8 plus 5 equal to 13? A means yes; B means no.", "A"),
    ("ret_07", "Answer with exactly A or B. Is 21 a prime number? A means yes; B means no.", "B"),
    ("ret_08", "Answer with exactly A or B. Is ice normally colder than boiling water? A means yes; B means no.", "A"),
]


@dataclass
class TokenizedRow:
    input_ids: list[int]
    attention_mask: list[int]
    labels: list[int]


class RowDataset(torch.utils.data.Dataset):
    def __init__(self, rows: list[TokenizedRow]):
        self.rows = rows

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, index: int) -> dict[str, list[int]]:
        row = self.rows[index]
        return {
            "input_ids": row.input_ids,
            "attention_mask": row.attention_mask,
            "labels": row.labels,
        }


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_skill(path: Path, limit: int = 12000) -> str:
    return path.read_text(encoding="utf-8")[:limit]


def prompt_for(skill_text: str | None, task: str, labels: Iterable[str]) -> str:
    label_text = ", ".join(labels)
    if skill_text:
        context = (
            "You are following the operational Skill below. Use its workflow and "
            "quality rules to classify the request.\n<SKILL>\n"
            + skill_text
            + "\n</SKILL>\n"
        )
    else:
        context = "No operational Skill is provided. Use only the request.\n"
    return (
        context
        + f"Choose exactly one label from: {label_text}.\n"
        + "Return only the label, with no explanation.\nREQUEST: "
        + task
        + "\nLABEL:"
    )


def tokenize_completion(
    tokenizer: Any,
    prompt: str,
    completion: str,
    max_length: int,
) -> TokenizedRow:
    prompt_ids = tokenizer(prompt, add_special_tokens=False)["input_ids"]
    completion_text = " " + completion + (tokenizer.eos_token or "")
    completion_ids = tokenizer(completion_text, add_special_tokens=False)["input_ids"]
    if not completion_ids:
        raise ValueError("completion tokenization produced no tokens")
    if len(completion_ids) >= max_length:
        input_ids = completion_ids[-max_length:]
        labels = list(input_ids)
    else:
        budget = max_length - len(completion_ids)
        prompt_ids = prompt_ids[-budget:]
        input_ids = prompt_ids + completion_ids
        labels = [-100] * len(prompt_ids) + list(completion_ids)
    return TokenizedRow(input_ids, [1] * len(input_ids), labels)


def build_target_rows(
    tokenizer: Any,
    skill_text: str | None,
    tasks: list[tuple[str, str, str]],
    max_length: int,
) -> tuple[RowDataset, list[dict[str, Any]]]:
    tokenized: list[TokenizedRow] = []
    manifest: list[dict[str, Any]] = []
    for task_id, task, label in tasks:
        prompt = prompt_for(skill_text, task, TARGET_LABELS)
        tokenized.append(tokenize_completion(tokenizer, prompt, label, max_length))
        manifest.append({"id": task_id, "task": task, "label": label, "condition": "target_skill"})
    return RowDataset(tokenized), manifest


def lora_key_parts(key: str) -> tuple[str, str] | None:
    prefix = "base_model.model."
    if not key.startswith(prefix):
        return None
    body = key[len(prefix) :]
    if body.endswith(".lora_A.weight"):
        return body[: -len(".lora_A.weight")], "lora_A"
    if body.endswith(".lora_B.weight"):
        return body[: -len(".lora_B.weight")], "lora_B"
    return None


def unmerge_old_lora(
    model: torch.nn.Module,
    merged_model_dir: Path,
    old_adapter_file: Path,
    old_alpha: float,
    old_rank: int,
) -> dict[str, float | int | str]:
    """Subtract the old LoRA from the merged model in-place.

    The operation is intentionally done in fp32 and copied back to the model
    dtype.  The remerge error measures numerical closure of this algebraic
    reconstruction; it does not prove the unavailable original base file.
    """
    del merged_model_dir
    tensors: dict[str, torch.Tensor] = {}
    with safe_open(str(old_adapter_file), framework="pt", device="cpu") as handle:
        for key in handle.keys():
            tensors[key] = handle.get_tensor(key)

    pairs: dict[str, dict[str, torch.Tensor]] = {}
    for key, tensor in tensors.items():
        parsed = lora_key_parts(key)
        if parsed is None:
            continue
        base_key, kind = parsed
        pairs.setdefault(base_key, {})[kind] = tensor

    errors: list[float] = []
    touched = 0
    scale = float(old_alpha) / float(old_rank)
    with torch.no_grad():
        for base_key, pair in sorted(pairs.items()):
            if "lora_A" not in pair or "lora_B" not in pair:
                continue
            parameter = model.get_parameter(base_key + ".weight")
            before = parameter.detach().float().cpu()
            delta = pair["lora_B"].float() @ pair["lora_A"].float()
            delta = delta * scale
            recovered = (before - delta).to(parameter.dtype)
            parameter.data.copy_(recovered.to(parameter.device))
            remerged = parameter.detach().float().cpu() + delta
            errors.append(float((remerged - before).abs().max().item()))
            touched += 1
    return {
        "old_adapter_file": str(old_adapter_file),
        "old_lora_modules": touched,
        "old_lora_scale": scale,
        "max_abs_remerge_error": max(errors) if errors else math.inf,
        "mean_abs_remerge_error": sum(errors) / len(errors) if errors else math.inf,
        "claim_boundary": "Algebraic unmerge of the local merged artifact; the original remote base checkpoint was not available.",
    }


def extract_prediction(text: str, labels: Iterable[str]) -> str:
    upper = text.upper()
    for label in labels:
        if re.search(r"\b" + re.escape(label.upper()) + r"\b", upper):
            return label
    return ""


def generate_one(model: Any, tokenizer: Any, prompt: str, device: str) -> str:
    # The task and LABEL field are at the end of the long Skill prompt.  Keep
    # the tail when the prompt exceeds the context budget; right truncation
    # would remove the actual question and only leave the Skill prose.
    previous_side = tokenizer.truncation_side
    tokenizer.truncation_side = "left"
    batch = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=1536)
    tokenizer.truncation_side = previous_side
    batch = {key: value.to(device) for key, value in batch.items()}
    with torch.no_grad():
        generated = model.generate(
            **batch,
            max_new_tokens=6,
            do_sample=False,
            pad_token_id=tokenizer.pad_token_id,
        )
    continuation = generated[0, batch["input_ids"].shape[1] :]
    return tokenizer.decode(continuation, skip_special_tokens=True).strip()


def evaluate_model(
    model: Any,
    tokenizer: Any,
    target_skill: str,
    wrong_skill: str,
    device: str,
) -> dict[str, Any]:
    model.eval()
    target_rows: list[dict[str, Any]] = []
    for task_id, task, label in EVAL_TASKS:
        for condition, skill_text in (
            ("target_skill", target_skill),
            ("no_skill", None),
            ("wrong_skill", wrong_skill),
        ):
            raw = generate_one(model, tokenizer, prompt_for(skill_text, task, TARGET_LABELS), device)
            pred = extract_prediction(raw, TARGET_LABELS)
            target_rows.append({"id": task_id, "condition": condition, "gold": label, "prediction": pred, "raw": raw})

    retention_rows: list[dict[str, Any]] = []
    for task_id, task, label in RETENTION_TASKS:
        raw = generate_one(model, tokenizer, task, device)
        pred = extract_prediction(raw, ("A", "B"))
        retention_rows.append({"id": task_id, "gold": label, "prediction": pred, "raw": raw})

    def accuracy(rows: list[dict[str, Any]]) -> float:
        return sum(row["gold"] == row["prediction"] for row in rows) / len(rows) if rows else 0.0

    by_condition = {
        condition: {
            "n": sum(row["condition"] == condition for row in target_rows),
            "correct": sum(row["condition"] == condition and row["gold"] == row["prediction"] for row in target_rows),
            "accuracy": accuracy([row for row in target_rows if row["condition"] == condition]),
        }
        for condition in ("target_skill", "no_skill", "wrong_skill")
    }
    return {
        "target": by_condition,
        "retention": {"n": len(retention_rows), "correct": sum(row["gold"] == row["prediction"] for row in retention_rows), "accuracy": accuracy(retention_rows)},
        "target_rows": target_rows,
        "retention_rows": retention_rows,
    }


def save_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--merged-model", type=Path, required=True)
    parser.add_argument("--old-adapter", type=Path, required=True)
    parser.add_argument("--target-skill", type=Path, required=True)
    parser.add_argument("--wrong-skill", type=Path, required=True)
    parser.add_argument("--train-context", choices=("target", "none", "wrong"), default="target")
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--compatibility-json", type=Path, default=None)
    parser.add_argument("--device", choices=("cuda", "cpu"), default="cuda")
    parser.add_argument("--epochs", type=float, default=2.0)
    parser.add_argument("--learning-rate", type=float, default=2e-4)
    parser.add_argument("--max-length", type=int, default=1536)
    parser.add_argument("--seed", type=int, default=123)
    args = parser.parse_args()

    if args.device == "cuda" and not torch.cuda.is_available():
        raise SystemExit("CUDA requested but unavailable")
    for path in (args.merged_model, args.old_adapter, args.target_skill, args.wrong_skill):
        if not path.exists():
            raise SystemExit(f"missing input: {path}")
    args.out_dir.mkdir(parents=True, exist_ok=True)
    random.seed(args.seed)
    torch.manual_seed(args.seed)

    target_text = read_skill(args.target_skill)
    wrong_text = read_skill(args.wrong_skill)
    if args.train_context == "target":
        training_text = target_text
    elif args.train_context == "wrong":
        training_text = wrong_text
    else:
        training_text = None
    tokenizer = AutoTokenizer.from_pretrained(str(args.merged_model), use_fast=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    dtype = torch.float16 if args.device == "cuda" else torch.float32
    model = AutoModelForCausalLM.from_pretrained(str(args.merged_model), dtype=dtype).to(args.device)
    model.config.pad_token_id = tokenizer.pad_token_id
    disable_optional_quant_dispatchers()

    old_adapter_config = args.old_adapter.parent / "adapter_config.json"
    if not old_adapter_config.exists():
        raise SystemExit(f"old adapter config missing beside checkpoint: {old_adapter_config}")
    adapter_cfg = json.loads(old_adapter_config.read_text(encoding="utf-8"))
    reconstruction = unmerge_old_lora(
        model,
        args.merged_model,
        args.old_adapter,
        old_alpha=float(adapter_cfg.get("lora_alpha", 32)),
        old_rank=int(adapter_cfg.get("r", 16)),
    )

    base_eval = evaluate_model(model, tokenizer, target_text, wrong_text, args.device)

    train_dataset, train_manifest = build_target_rows(tokenizer, training_text, TRAIN_TASKS, args.max_length)
    save_jsonl(args.out_dir / "train_manifest.jsonl", train_manifest)
    save_jsonl(args.out_dir / "heldout_manifest.jsonl", [{"id": i, "task": t, "label": y} for i, t, y in EVAL_TASKS])

    model.config.use_cache = False
    model.gradient_checkpointing_enable()
    peft_config = LoraConfig(
        r=8,
        lora_alpha=16,
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    )
    model = get_peft_model(model, peft_config)
    model.print_trainable_parameters()
    collator = DataCollatorForSeq2Seq(
        tokenizer=tokenizer,
        model=model,
        label_pad_token_id=-100,
        pad_to_multiple_of=8 if args.device == "cuda" else None,
    )
    training_args = TrainingArguments(
        output_dir=str(args.out_dir / "trainer"),
        num_train_epochs=args.epochs,
        per_device_train_batch_size=2,
        gradient_accumulation_steps=4,
        learning_rate=args.learning_rate,
        lr_scheduler_type="cosine",
        warmup_ratio=0.05,
        logging_steps=4,
        save_strategy="no",
        seed=args.seed,
        fp16=args.device == "cuda",
        bf16=False,
        gradient_checkpointing=True,
        optim="adamw_torch",
        report_to=[],
        remove_unused_columns=False,
    )
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        data_collator=collator,
    )
    trainer.train()

    adapter_dir = args.out_dir / "adapter"
    trainer.save_model(str(adapter_dir))
    tokenizer.save_pretrained(str(adapter_dir))

    model.eval()
    merged = model.merge_and_unload()
    merged.config.use_cache = True
    merged_dir = args.out_dir / "merged_model"
    merged.save_pretrained(str(merged_dir), safe_serialization=True, max_shard_size="2GB")
    tokenizer.save_pretrained(str(merged_dir))

    adapted_eval = evaluate_model(merged, tokenizer, target_text, wrong_text, args.device)
    compatibility = None
    if args.compatibility_json and args.compatibility_json.exists():
        compatibility = json.loads(args.compatibility_json.read_text(encoding="utf-8"))

    manifest = {
        "experiment": "skill_compatibility_weight_adaptation",
        "base_starting_point": str(args.merged_model),
        "old_adapter_unmerged": str(args.old_adapter),
        "target_skill": str(args.target_skill),
        "wrong_skill": str(args.wrong_skill),
        "train_context": args.train_context,
        "target_skill_sha256": sha256_file(args.target_skill),
        "wrong_skill_sha256": sha256_file(args.wrong_skill),
        "compatibility_measurement": compatibility,
        "reconstruction": reconstruction,
        "new_adapter": str(adapter_dir),
        "new_merged_model": str(merged_dir),
        "train_examples": len(TRAIN_TASKS),
        "heldout_examples": len(EVAL_TASKS),
        "retention_examples": len(RETENTION_TASKS),
        "training": {"epochs": args.epochs, "learning_rate": args.learning_rate, "new_lora_r": 8, "new_lora_alpha": 16},
        "base_eval": base_eval,
        "adapted_eval": adapted_eval,
        "claim_boundary": "This is a single 360M full-precision local model run with a small held-out classification suite. It is not evidence of general LLM capability reallocation or a clean remote-base reproduction.",
    }
    (args.out_dir / "run_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"out_dir": str(args.out_dir), "reconstruction": reconstruction, "base": base_eval["target"], "adapted": adapted_eval["target"], "retention_base": base_eval["retention"], "retention_adapted": adapted_eval["retention"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
