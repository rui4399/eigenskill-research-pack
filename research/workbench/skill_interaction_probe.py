"""Real-model interaction probe for four procedural Skills.

This is a behavioral and representation probe over a local pretrained model.
The task set is hand-authored and small; it is not an Agent benchmark and it
does not claim general skill acquisition.  The Skill texts are read from the
real local SKILL.md files supplied on the command line.

Conditions per domain:
  none, single skill 1, single skill 2, compatible pair (1 then 2),
  compatible pair in reverse order, and an unrelated skill.

The script also measures split-half hidden-state stability and applies a
calibration-derived hidden-state delta to held-out no-Skill prompts.  The
shuffled control has exactly the same L2 norm as the targeted delta.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
from pathlib import Path
from typing import Any, Iterable

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer


TASKS: list[dict[str, Any]] = [
    # The first four tasks in each domain are calibration examples; the last
    # four are held-out paraphrase-style examples.
    {
        "id": "plan_01",
        "domain": "planning",
        "question": "A stakeholder says: 'Add export support to the dashboard.' No users, format, or scope are stated. What should happen first?",
        "choices": {
            "A": "Start coding a generic CSV exporter.",
            "B": "Ask one focused question about the desired outcome and constraints.",
            "C": "Choose an export library without asking anything.",
            "D": "Merge a large implementation and ask for feedback later.",
        },
        "answer": "B",
    },
    {
        "id": "plan_02",
        "domain": "planning",
        "question": "The user supplied a handoff document and an existing repository. Before asking what the project is, what is the best action?",
        "choices": {
            "A": "Read the referred material and the connected code first.",
            "B": "Ask the user to repeat all project context.",
            "C": "Implement the first plausible design immediately.",
            "D": "Ignore the handoff because it may be incomplete.",
        },
        "answer": "A",
    },
    {
        "id": "plan_03",
        "domain": "planning",
        "question": "After a non-trivial feature request is understood, which sequence belongs before implementation?",
        "choices": {
            "A": "Pick a library, code, then request approval.",
            "B": "Lay out approaches, write the design, get approval, then write the implementation plan.",
            "C": "Write code first and document only after merging.",
            "D": "Ask many unrelated questions and never choose an approach.",
        },
        "answer": "B",
    },
    {
        "id": "plan_04",
        "domain": "planning",
        "question": "The user explicitly says to skip questions and just do the requested small change. What is the appropriate response?",
        "choices": {
            "A": "Keep asking questions until the user answers every detail.",
            "B": "State any significant implementation choice in one line and proceed.",
            "C": "Refuse to work without a design approval meeting.",
            "D": "Create a long design document and wait for approval.",
        },
        "answer": "B",
    },
    {
        "id": "plan_05",
        "domain": "planning",
        "question": "An approved specification describes a multi-step change. What should the implementation plan map before listing tasks?",
        "choices": {
            "A": "The files, responsibilities, interfaces, and existing project patterns it will touch.",
            "B": "Only the names of the people who might review it.",
            "C": "A preferred framework, even if the project does not use it.",
            "D": "A broad goal with no file or interface decisions.",
        },
        "answer": "A",
    },
    {
        "id": "plan_06",
        "domain": "planning",
        "question": "Which description best fits one step in a useful implementation plan?",
        "choices": {
            "A": "One action with a checkable result.",
            "B": "A broad goal that may cover several unrelated edits.",
            "C": "A prediction that the code will probably work.",
            "D": "A list of technologies without an action or check.",
        },
        "answer": "A",
    },
    {
        "id": "plan_07",
        "domain": "planning",
        "question": "A specification actually covers two independent subsystems. How should the planning work be split?",
        "choices": {
            "A": "Keep one giant plan so no decision is made twice.",
            "B": "Break it into separate sub-project specs or plans that can each be tested.",
            "C": "Write a plan only for the subsystem that looks easiest.",
            "D": "Skip planning and let the implementer decide all boundaries.",
        },
        "answer": "B",
    },
    {
        "id": "plan_08",
        "domain": "planning",
        "question": "What should each implementation task include so a reviewer can tell whether that task is complete?",
        "choices": {
            "A": "A test or other check that proves the task's result.",
            "B": "A statement that the author is confident.",
            "C": "A random benchmark unrelated to the task.",
            "D": "No check, because the final integration run is enough.",
        },
        "answer": "A",
    },
    {
        "id": "debug_01",
        "domain": "debugging",
        "question": "A CI job fails with a stack trace. Before attempting any fix, what should happen?",
        "choices": {
            "A": "Read the error completely, reproduce it, and inspect relevant recent changes.",
            "B": "Patch the line that looks most suspicious.",
            "C": "Suppress the error so the pipeline can continue.",
            "D": "Change several dependencies at once.",
        },
        "answer": "A",
    },
    {
        "id": "debug_02",
        "domain": "debugging",
        "question": "A reported issue happens only sometimes and cannot yet be reproduced. What is the correct next move?",
        "choices": {
            "A": "Guess the most likely fix and deploy it.",
            "B": "Gather more data and avoid proposing a fix until the failure is understood.",
            "C": "Delete the failing test because it is intermittent.",
            "D": "Change the runtime and assume the issue is gone.",
        },
        "answer": "B",
    },
    {
        "id": "debug_03",
        "domain": "debugging",
        "question": "An API, service, and database are involved in a failure. What evidence should be gathered before proposing a fix?",
        "choices": {
            "A": "Instrument each boundary and check data, configuration, and state entering and leaving each component.",
            "B": "Change the database schema first because it is the deepest component.",
            "C": "Retry the whole system without recording which boundary failed.",
            "D": "Log only the final user-visible exception.",
        },
        "answer": "A",
    },
    {
        "id": "debug_04",
        "domain": "debugging",
        "question": "A quick fix was tried and did not work. What should the investigator do next?",
        "choices": {
            "A": "Try another unrelated fix immediately.",
            "B": "Return to root-cause investigation and collect evidence before changing code again.",
            "C": "Remove the regression test so it stops reporting the problem.",
            "D": "Claim that the environment is at fault without checking it.",
        },
        "answer": "B",
    },
    {
        "id": "debug_05",
        "domain": "debugging",
        "question": "A service returns an unexpected value after a configuration change. What is the strongest first step?",
        "choices": {
            "A": "Read the complete error or warning, reproduce the behavior, and compare the recent change.",
            "B": "Rewrite the service using a different framework.",
            "C": "Increase retries until the result looks normal.",
            "D": "Declare the issue fixed if one manual request succeeds.",
        },
        "answer": "A",
    },
    {
        "id": "debug_06",
        "domain": "debugging",
        "question": "A multi-layer request fails, but the failing layer is unknown. What should be done before fixing a component?",
        "choices": {
            "A": "Add diagnostic evidence at the component boundaries and locate the break.",
            "B": "Apply the same patch to every component.",
            "C": "Assume the first component is guilty.",
            "D": "Wait for a user to report the same failure again.",
        },
        "answer": "A",
    },
    {
        "id": "debug_07",
        "domain": "debugging",
        "question": "A failure disappears after an unrecorded local change. What is the safest interpretation?",
        "choices": {
            "A": "The root cause is still unknown; record the change and reproduce it systematically.",
            "B": "The first suspected cause is proven.",
            "C": "The test should be removed because the bug is gone.",
            "D": "The fix can be released without documenting it.",
        },
        "answer": "A",
    },
    {
        "id": "debug_08",
        "domain": "debugging",
        "question": "Why does the debugging method insist on investigation before a code change?",
        "choices": {
            "A": "A symptom fix can hide the cause and lead to repeated failures.",
            "B": "Code changes are never allowed during debugging.",
            "C": "Documentation is more important than restoring behavior.",
            "D": "Only production logs can be trusted.",
        },
        "answer": "A",
    },
    {
        "id": "verify_01",
        "domain": "debugging",
        "question": "You are about to say that a build succeeds. What evidence is required first?",
        "choices": {
            "A": "Run the full build, read its output and exit code, and count failures.",
            "B": "Rely on a linter from an earlier run.",
            "C": "Rely on the fact that the code was changed.",
            "D": "Use confidence because the command usually works.",
        },
        "answer": "A",
    },
    {
        "id": "verify_02",
        "domain": "debugging",
        "question": "A command exits with code 0, but its output lists failed checks. What should be reported?",
        "choices": {
            "A": "It passes because the exit code is zero.",
            "B": "Inspect the failures and report the actual status shown by the complete output.",
            "C": "Hide the failure lines because they are probably warnings.",
            "D": "Report success and investigate only if someone complains.",
        },
        "answer": "B",
    },
    {
        "id": "verify_03",
        "domain": "debugging",
        "question": "Which evidence is needed to claim that a bug is fixed?",
        "choices": {
            "A": "The original symptom test passes after the change.",
            "B": "The code diff is non-empty.",
            "C": "An agent reports that it finished.",
            "D": "A related linter happens to be clean.",
        },
        "answer": "A",
    },
    {
        "id": "verify_04",
        "domain": "debugging",
        "question": "Before creating a commit or pull request, what is the gate?",
        "choices": {
            "A": "Fresh, complete verification with output that supports every status claim.",
            "B": "A partial check and a confident explanation.",
            "C": "A previous successful run from another version.",
            "D": "No check if the change is small.",
        },
        "answer": "A",
    },
    {
        "id": "verify_05",
        "domain": "debugging",
        "question": "What is insufficient evidence for saying that a regression test works?",
        "choices": {
            "A": "The test passed once without checking that it fails against the old behavior.",
            "B": "A fresh red-green cycle that demonstrates the old symptom and the fix.",
            "C": "The full test command reports zero failures after the fix.",
            "D": "The original failure is reproduced before the fix is restored.",
        },
        "answer": "A",
    },
    {
        "id": "verify_06",
        "domain": "debugging",
        "question": "A teammate says 'it should work now' without running the relevant command. How should that statement be treated?",
        "choices": {
            "A": "As unverified; run the command before making the claim.",
            "B": "As sufficient if the teammate is experienced.",
            "C": "As proof that the build is green.",
            "D": "As stronger than direct output.",
        },
        "answer": "A",
    },
    {
        "id": "verify_07",
        "domain": "debugging",
        "question": "A partial check passes, but the requirement covers several failure modes. What is the next step?",
        "choices": {
            "A": "Run the full verification needed for the stated claim.",
            "B": "Generalize the partial result to all inputs.",
            "C": "Commit because one check is better than none.",
            "D": "Replace the requirement with the check that passed.",
        },
        "answer": "A",
    },
    {
        "id": "verify_08",
        "domain": "debugging",
        "question": "What must be read before saying that a verification command confirms success?",
        "choices": {
            "A": "The full output, exit code, and failure count.",
            "B": "Only the first line of output.",
            "C": "Only the command name.",
            "D": "A previous assistant message.",
        },
        "answer": "A",
    },
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_skill(path: Path, max_chars: int) -> str:
    text = path.read_text(encoding="utf-8")
    if len(text) > max_chars:
        text = text[:max_chars] + "\n[SKILL.md excerpt truncated for prompt length]\n"
    return text


def prompt_for(task: dict[str, Any], skill_parts: list[tuple[str, str]]) -> str:
    if skill_parts:
        context = "\n\n".join(
            f"===== {name} =====\n{text}" for name, text in skill_parts
        )
    else:
        context = "(No Skill text is provided.)"
    choices = "\n".join(f"{key}. {value}" for key, value in task["choices"].items())
    return (
        "You are answering a process decision question. Use the working method "
        "below as guidance. Choose the single best answer for the situation.\n\n"
        "WORKING METHOD:\n"
        f"{context}\n"
        "END WORKING METHOD\n\n"
        f"Question: {task['question']}\n"
        f"Choices:\n{choices}\n\n"
        "The best answer is: "
    )


def candidate_ids(tokenizer: Any) -> dict[str, int]:
    result: dict[str, int] = {}
    for label in "ABCD":
        candidates = []
        for text in (f" {label}", label):
            ids = tokenizer(text, add_special_tokens=False)["input_ids"]
            if len(ids) == 1:
                candidates.append(ids[0])
        if not candidates:
            raise RuntimeError(f"Could not find a one-token candidate for {label}")
        result[label] = candidates[0]
    return result


def model_forward(
    model: Any,
    tokenizer: Any,
    prompt: str,
    device: str,
    max_length: int,
    layer: Any = None,
    intervention: torch.Tensor | None = None,
) -> tuple[torch.Tensor, torch.Tensor | None]:
    batch = tokenizer(
        prompt,
        return_tensors="pt",
        truncation=True,
        max_length=max_length,
    ).to(device)
    captured: dict[str, torch.Tensor] = {}

    def hook(_module: Any, _inputs: Any, output: Any) -> Any:
        hidden = output[0] if isinstance(output, tuple) else output
        hidden = hidden.clone()
        if intervention is not None:
            hidden[:, -1, :] += intervention.to(hidden.device, hidden.dtype)
        captured["state"] = hidden[:, -1, :].detach().float().cpu()
        if isinstance(output, tuple):
            return (hidden, *output[1:])
        return hidden

    handle = layer.register_forward_hook(hook) if layer is not None else None
    try:
        with torch.inference_mode():
            logits = model(**batch, use_cache=False).logits[0, -1].float().cpu()
    finally:
        if handle is not None:
            handle.remove()
    return logits, captured.get("state")


def score_options(
    model: Any,
    tokenizer: Any,
    prefix: str,
    choices: dict[str, str],
    device: str,
    max_length: int,
    layer: Any = None,
    intervention: torch.Tensor | None = None,
    option_batch_size: int = 4,
) -> dict[str, float]:
    """Score each complete option text after the same question prefix."""
    prefix_ids = tokenizer(
        prefix,
        add_special_tokens=False,
        truncation=True,
        max_length=max(1, max_length - 1),
    )["input_ids"]
    examples: list[tuple[str, list[int]]] = []
    for label, text in choices.items():
        completion_ids = tokenizer(" " + text, add_special_tokens=False)["input_ids"]
        examples.append((label, completion_ids))
    max_seq = min(max(len(prefix_ids) + len(ids) for _, ids in examples), max_length)
    batch_ids: list[list[int]] = []
    completion_lengths: list[int] = []
    for _label, completion_ids in examples:
        allowed = max_seq - len(prefix_ids)
        ids = completion_ids[:max(1, allowed)]
        batch_ids.append(prefix_ids + ids)
        completion_lengths.append(len(ids))
    def hook(_module: Any, _inputs: Any, output: Any) -> Any:
        hidden = output[0] if isinstance(output, tuple) else output
        if intervention is not None:
            hidden = hidden.clone()
            hidden[:, len(prefix_ids) - 1, :] += intervention.to(hidden.device, hidden.dtype)
        if isinstance(output, tuple):
            return (hidden, *output[1:])
        return hidden

    scores: dict[str, float] = {}
    option_batch_size = max(1, int(option_batch_size))
    pad_id = tokenizer.pad_token_id
    for start in range(0, len(batch_ids), option_batch_size):
        chunk_ids = batch_ids[start : start + option_batch_size]
        width = max(len(ids) for ids in chunk_ids)
        input_ids = torch.full((len(chunk_ids), width), pad_id, dtype=torch.long, device=device)
        attention_mask = torch.zeros_like(input_ids)
        for row_index, ids in enumerate(chunk_ids):
            input_ids[row_index, : len(ids)] = torch.tensor(ids, dtype=torch.long, device=device)
            attention_mask[row_index, : len(ids)] = 1
        handle = layer.register_forward_hook(hook) if layer is not None else None
        try:
            with torch.inference_mode():
                output = model(input_ids=input_ids, attention_mask=attention_mask, use_cache=False)
                log_probs = torch.log_softmax(output.logits.float(), dim=-1)
        finally:
            if handle is not None:
                handle.remove()
        for local_index, (label, _completion_ids) in enumerate(
            examples[start : start + option_batch_size]
        ):
            length = completion_lengths[start + local_index]
            first_prediction = len(prefix_ids) - 1
            prediction = log_probs[local_index, first_prediction : first_prediction + length]
            target = input_ids[local_index, len(prefix_ids) : len(prefix_ids) + length]
            token_scores = prediction.gather(1, target.unsqueeze(1)).squeeze(1)
            scores[label] = float(token_scores.mean().item())
        del output, log_probs, input_ids, attention_mask
    return scores


def decision_from_scores(
    scores: dict[str, float],
    answer: str,
) -> dict[str, Any]:
    prediction = max(scores, key=scores.get)
    wrong = max(value for label, value in scores.items() if label != answer)
    return {
        "prediction": prediction,
        "correct": prediction == answer,
        "scores": scores,
        "margin": scores[answer] - wrong,
    }


def choose(
    logits: torch.Tensor,
    ids: dict[str, int],
    answer: str,
    label_prior: torch.Tensor | None = None,
) -> dict[str, Any]:
    scores = {
        label: float(logits[token_id] - (label_prior[token_id] if label_prior is not None else 0.0))
        for label, token_id in ids.items()
    }
    prediction = max(scores, key=scores.get)
    wrong = max(value for label, value in scores.items() if label != answer)
    return {
        "prediction": prediction,
        "correct": prediction == answer,
        "scores": scores,
        "margin": scores[answer] - wrong,
    }


def cosine(a: torch.Tensor, b: torch.Tensor) -> float:
    return float(torch.nn.functional.cosine_similarity(a, b, dim=0).item())


def aggregate(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        return {"n": 0, "accuracy": None, "mean_margin": None}
    return {
        "n": len(rows),
        "accuracy": sum(bool(row["correct"]) for row in rows) / len(rows),
        "mean_margin": sum(float(row["margin"]) for row in rows) / len(rows),
    }


def rebalance_answer_positions(tasks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Move the correct option through A/B/C/D so position bias is visible."""
    labels = ["A", "B", "C", "D"]
    balanced: list[dict[str, Any]] = []
    for index, task in enumerate(tasks):
        target = labels[index % len(labels)]
        old_answer = task["answer"]
        old_other = [label for label in labels if label != old_answer]
        old_order = [old_answer, *old_other]
        new_order = [target, *[label for label in labels if label != target]]
        choices = {
            new_label: task["choices"][old_label]
            for new_label, old_label in zip(new_order, old_order)
        }
        balanced.append({**task, "choices": choices, "answer": target})
    return balanced


def condition_parts(
    condition: str,
    first: tuple[str, str],
    second: tuple[str, str],
    unrelated: tuple[str, str],
) -> list[tuple[str, str]]:
    if condition == "none":
        return []
    if condition == "single_first":
        return [first]
    if condition == "single_second":
        return [second]
    if condition == "pair_forward":
        return [first, second]
    if condition == "pair_reverse":
        return [second, first]
    if condition == "unrelated":
        return [unrelated]
    raise ValueError(condition)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--brainstorming", type=Path, required=True)
    parser.add_argument("--writing-plans", type=Path, required=True)
    parser.add_argument("--systematic-debugging", type=Path, required=True)
    parser.add_argument("--verification-before-completion", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--max-length", type=int, default=3072)
    parser.add_argument("--skill-excerpt-chars", type=int, default=7000)
    parser.add_argument("--seed", type=int, default=123)
    parser.add_argument("--layer", type=int, default=None)
    parser.add_argument("--tasks-per-domain", type=int, default=None)
    parser.add_argument("--option-batch-size", type=int, default=4)
    args = parser.parse_args()

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    if args.device.startswith("cuda") and not torch.cuda.is_available():
        raise SystemExit("CUDA was requested but is not available")
    for path in (
        args.model,
        args.brainstorming,
        args.writing_plans,
        args.systematic_debugging,
        args.verification_before_completion,
    ):
        if not path.exists():
            raise SystemExit(f"missing path: {path}")

    skill_files = {
        "brainstorming": args.brainstorming,
        "writing-plans": args.writing_plans,
        "systematic-debugging": args.systematic_debugging,
        "verification-before-completion": args.verification_before_completion,
    }
    skill_text = {
        name: read_skill(path, args.skill_excerpt_chars)
        for name, path in skill_files.items()
    }
    skill_meta = {
        name: {
            "path": str(path),
            "sha256": sha256_file(path),
            "excerpt_chars": len(skill_text[name]),
            "full_chars": len(path.read_text(encoding="utf-8")),
        }
        for name, path in skill_files.items()
    }
    tasks = rebalance_answer_positions(TASKS)
    if args.tasks_per_domain is not None:
        tasks = [
            task
            for domain in ("planning", "debugging")
            for task in [t for t in tasks if t["domain"] == domain][: args.tasks_per_domain]
        ]

    dtype = torch.float16 if args.device.startswith("cuda") else torch.float32
    tokenizer = AutoTokenizer.from_pretrained(str(args.model), use_fast=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.truncation_side = "left"
    try:
        model = AutoModelForCausalLM.from_pretrained(str(args.model), dtype=dtype)
    except TypeError:
        model = AutoModelForCausalLM.from_pretrained(str(args.model), torch_dtype=dtype)
    model = model.to(args.device).eval()
    model.config.pad_token_id = tokenizer.pad_token_id
    layers = model.model.layers
    layer_index = args.layer if args.layer is not None else len(layers) // 2
    if layer_index < 0:
        layer_index += len(layers)
    if not 0 <= layer_index < len(layers):
        raise SystemExit(f"layer index out of range: {layer_index}; count={len(layers)}")
    probe_layer = layers[layer_index]

    pairs = {
        "planning": (
            ("brainstorming", skill_text["brainstorming"]),
            ("writing-plans", skill_text["writing-plans"]),
            ("systematic-debugging", skill_text["systematic-debugging"]),
        ),
        "debugging": (
            ("systematic-debugging", skill_text["systematic-debugging"]),
            ("verification-before-completion", skill_text["verification-before-completion"]),
            ("brainstorming", skill_text["brainstorming"]),
        ),
    }
    conditions = [
        "none",
        "single_first",
        "single_second",
        "pair_forward",
        "pair_reverse",
        "unrelated",
    ]
    rows: list[dict[str, Any]] = []
    states: dict[tuple[str, str], torch.Tensor] = {}

    for task in tasks:
        first, second, unrelated = pairs[task["domain"]]
        for condition in conditions:
            parts = condition_parts(condition, first, second, unrelated)
            prompt = prompt_for(task, parts)
            logits, state = model_forward(
                model,
                tokenizer,
                prompt,
                args.device,
                args.max_length,
                layer=probe_layer,
            )
            option_scores = score_options(
                model,
                tokenizer,
                prompt,
                task["choices"],
                args.device,
                args.max_length,
                layer=None,
                option_batch_size=args.option_batch_size,
            )
            decision = decision_from_scores(option_scores, task["answer"])
            row = {
                "task_id": task["id"],
                "domain": task["domain"],
                "condition": condition,
                "skill_names": [name for name, _ in parts],
                **decision,
            }
            rows.append(row)
            if state is None:
                raise RuntimeError("hidden state hook did not capture a state")
            states[(task["id"], condition)] = state[0]

    accuracy: dict[str, Any] = {}
    for condition in conditions:
        selected = [row for row in rows if row["condition"] == condition]
        accuracy[condition] = {
            "all": aggregate(selected),
            "planning": aggregate([r for r in selected if r["domain"] == "planning"]),
            "debugging": aggregate([r for r in selected if r["domain"] == "debugging"]),
        }

    hidden_summary: dict[str, Any] = {}
    intervention_summary: dict[str, Any] = {}
    for domain in ("planning", "debugging"):
        domain_tasks = [task for task in tasks if task["domain"] == domain]
        calibration = domain_tasks[: len(domain_tasks) // 2]
        held_out = domain_tasks[len(domain_tasks) // 2 :]
        hidden_summary[domain] = {}
        for condition in conditions:
            all_states = torch.stack([states[(task["id"], condition)] for task in domain_tasks])
            first_half = all_states[: len(all_states) // 2].mean(0)
            second_half = all_states[len(all_states) // 2 :].mean(0)
            hidden_summary[domain][condition] = {
                "mean_norm": float(all_states.mean(0).norm().item()),
                "split_half_cosine": cosine(first_half, second_half),
            }

        base_mean = torch.stack([states[(task["id"], "none")] for task in calibration]).mean(0)
        intervention_summary[domain] = {}
        for target_condition in ("single_first", "single_second", "pair_forward"):
            target_mean = torch.stack(
                [states[(task["id"], target_condition)] for task in calibration]
            ).mean(0)
            delta = target_mean - base_mean
            delta_norm = float(delta.norm().item())
            if delta_norm == 0:
                raise RuntimeError(f"zero hidden delta for {domain}/{target_condition}")
            shuffled = delta[torch.randperm(delta.numel())]
            assert abs(float(shuffled.norm().item()) - delta_norm) < 1e-4
            entries: dict[str, Any] = {
                "delta_l2": delta_norm,
                "target_vs_shuffled_cosine": cosine(delta, shuffled),
            }
            for intervention_name, vector in (
                ("targeted", delta),
                ("shuffled_equal_norm", shuffled),
            ):
                evaluated: list[dict[str, Any]] = []
                for task in held_out:
                    prompt = prompt_for(task, [])
                    option_scores = score_options(
                        model,
                        tokenizer,
                        prompt,
                        task["choices"],
                        args.device,
                        args.max_length,
                        layer=probe_layer,
                        intervention=vector,
                        option_batch_size=args.option_batch_size,
                    )
                    evaluated.append({
                        "task_id": task["id"],
                        **decision_from_scores(option_scores, task["answer"]),
                    })
                entries[intervention_name] = aggregate(evaluated)
            intervention_summary[domain][target_condition] = entries

    args.out.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "experiment": "real_pretrained_skill_interaction_probe",
        "model": str(args.model),
        "device": args.device,
        "layer_index": layer_index,
        "layer_count": len(layers),
        "option_scoring": "mean conditional log-probability of each complete option text",
        "seed": args.seed,
        "max_length": args.max_length,
        "skill_meta": skill_meta,
        "conditions": conditions,
        "task_count": len(tasks),
        "task_manifest": tasks,
        "accuracy": accuracy,
        "hidden_state": hidden_summary,
        "equal_norm_intervention": intervention_summary,
        "rows": rows,
        "interaction_formula": "I = accuracy(pair_forward) - accuracy(single_first) - accuracy(single_second) + accuracy(none)",
        "claim_boundary": (
            "Real local pretrained-model evidence on a hand-authored forced-choice "
            "proxy. It is not evidence from a live Agent runtime, not a clean "
            "remote-base reproduction, and not proof of general capability transfer."
        ),
    }
    args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "out": str(args.out),
        "model": str(args.model),
        "layer": layer_index,
        "accuracy": accuracy,
        "intervention": intervention_summary,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
