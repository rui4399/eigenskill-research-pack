"""Qwen2.5-1.5B reference-model calibration on the frozen value-feedback protocol."""
import json
from pathlib import Path

import r271_staged_workflow_probe as pilot
import r271_controlled_diagnosis_eval as previous
import r271_value_feedback_calibration as frozen
import round271_qwen_smoke as model_source


MODEL = "/home/rui/models/Qwen2.5-1.5B-Instruct"
LOG_PATH = pilot.ROOT / "outputs/r271_qwen25_reference_calibration.log"


def main():
    assert not LOG_PATH.exists(), "log already exists; refusing to overwrite"
    previous.CASES = frozen.CASES
    previous.DIAGNOSE_SKILL = frozen.DIAGNOSE_SKILL
    model_source.MODEL = MODEL
    with LOG_PATH.open("x", encoding="utf-8") as log:
        pilot.LOG = log
        skill_path = pilot.ROOT / "data/cross_family_skill_snapshots/systematic-debugging/SKILL.md"
        pilot.record("protocol", dataset_role="reference_model_development_calibration",
                     cases=frozen.CASES, arms=previous.ARMS, seed=0,
                     model="Qwen2.5-1.5B-Instruct BF16 greedy", model_path=MODEL,
                     allowances={"direct": [768, 768, 128],
                                 "diagnose_plain": [160, 768, 768, 128],
                                 "diagnose_skill": [160, 768, 768, 128]},
                     max_decisions=10, max_tools=12, max_generated_total=5120,
                     context_limit=32768,
                     prompts={"plain": previous.DIAGNOSE_PLAIN,
                              "skill": frozen.DIAGNOSE_SKILL,
                              "repair": previous.REPAIR,
                              "retry": previous.RETRY,
                              "verify": previous.VERIFY},
                     skill_source_sha256=pilot.digest(skill_path.read_bytes()),
                     caveat="Same four adaptive development tasks and runner as 0.8B value-feedback calibration; only model path changes. Model family, pretraining, tokenizer and chat template also change. No parameter-count or Skill-mechanism causal claim.",
                     runner_source=Path(__file__).read_text(encoding="utf-8"))
        previous.reference_check()
        backend = pilot.QwenBackend()
        backend.torch.manual_seed(0)
        results = []
        for index, case in enumerate(frozen.CASES):
            order = previous.ARMS[index % 3:] + previous.ARMS[:index % 3]
            for arm in order:
                results.append(previous.run_case(backend, case, arm))
        for arm in previous.ARMS:
            rows = [r for r in results if r["arm"] == arm]
            stats = dict(arm=arm, runs=len(rows),
                         first_public_passes=sum(r["first_public_pass"] for r in rows),
                         public_passes=sum(r["public_pass"] for r in rows),
                         final_passes=sum(r["final_pass"] for r in rows),
                         accepted_edits=sum(r["accepted_edits"] for r in rows),
                         generated_tokens=sum(r["generated_tokens"] for r in rows),
                         input_tokens=sum(r["input_tokens"] for r in rows),
                         tool_calls=sum(r["tool_calls"] for r in rows),
                         seconds=round(sum(r["seconds"] for r in rows), 2))
            pilot.record("aggregate", **stats)
            print("TOTAL", json.dumps(stats, sort_keys=True), flush=True)
        assert len(results) == len(frozen.CASES) * len(previous.ARMS) == 12
        pilot.record("completed", runs=len(results),
                     all_replays_match=all(r["replay_match"] for r in results))
        print("COMPLETED", str(LOG_PATH), flush=True)


if __name__ == "__main__":
    main()
