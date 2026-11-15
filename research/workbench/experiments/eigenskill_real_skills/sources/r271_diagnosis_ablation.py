"""Paired development probe: direct repair versus explicit diagnosis."""
import json
import tempfile
import time
from pathlib import Path

import r271_staged_workflow_probe as pilot


ARMS = ("direct", "diagnose")
CASES = pilot.CASE_NAMES
LOG_PATH = pilot.ROOT / "outputs/r271_diagnosis_ablation.log"
DIRECT_SYSTEM = pilot.STAGE_SYSTEM["repair"]
DIAGNOSE_SYSTEM = pilot.STAGE_SYSTEM["diagnose"]
RETRY_SYSTEM = pilot.STAGE_SYSTEM["retry"]
VERIFY_SYSTEM = pilot.STAGE_SYSTEM["verify"]
TOTAL_STAGE_ALLOWANCE = 160 + 768 + 768 + 128


def generate(meter, system, user, allowance):
    return meter.generate([{"role": "system", "content": system},
                           {"role": "user", "content": user}], allowance)[0]


def run_variant(backend, case, arm):
    start = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="r271-diagnosis-") as folder:
        project, hidden = pilot.make_case(Path(folder), case)
        wf = pilot.workflow(project, hidden)
        meter = pilot.MeteredBackend(backend, case, arm)
        try:
            task = wf.call("read_file", path="TASK.md")["content"]
            initial = wf.call("read_file", path="solution.py")
            before = wf.call("run_public_tests")
            context = (f"TASK.md:\n{task}\n\nsolution.py:\n{initial['content']}\n\n"
                       f"PUBLIC TEST RESULT:\n{pilot.test_text(before)}")
            diagnosis = None
            if arm == "diagnose":
                diagnosis = generate(meter, DIAGNOSE_SYSTEM, context, 160).strip()
            current, post = initial, before
            attempts = []
            previous_candidate = None
            for attempt in range(2):
                if attempt == 0:
                    user = context
                    if diagnosis is not None:
                        user += "\n\n" + diagnosis
                    user += "\n\nOutput a complete corrected solution.py in one ```python code block."
                    system = DIRECT_SYSTEM
                    allowance = 928 if arm == "direct" else 768
                else:
                    user = (f"TASK.md:\n{task}\n\nCURRENT solution.py:\n{current['content']}\n\n"
                            f"LATEST PUBLIC TEST RESULT OR EDIT ERROR:\n{pilot.test_text(post)}\n\n"
                            + (f"Earlier diagnosis:\n{diagnosis}\n\n" if diagnosis is not None else "")
                            + "Output a new complete corrected solution.py in one ```python code block.")
                    system, allowance = RETRY_SYSTEM, 768
                raw = generate(meter, system, user, allowance)
                row = {"attempt": attempt + 1, "edit_accepted": False}
                try:
                    candidate = pilot.code_block(raw)
                    row.update(candidate=candidate,
                               versus_current=pilot.similarity(current["content"], candidate),
                               versus_original=pilot.similarity(initial["content"], candidate))
                    if previous_candidate is not None:
                        row["versus_previous_candidate"] = pilot.similarity(previous_candidate, candidate)
                    previous_candidate = candidate
                    if candidate.strip() == current["content"].strip():
                        raise ValueError("IDENTICAL_CODE")
                    edit = wf.call("edit_file", path="solution.py", mode="overwrite",
                                   expected_revision=current["revision"], content=candidate)
                    current = wf.call("read_file", path="solution.py")
                    assert current["content"] == candidate and current["sha256"] == edit["after_sha256"]
                    post = wf.call("run_public_tests")
                    assert post["revision"] == edit["revision"]
                    row.update(edit_accepted=True, edit=edit, persistent_read=current, public=post)
                except (ValueError, KeyError, AssertionError) as exc:
                    row["error"] = type(exc).__name__ + ": " + str(exc)
                    post = {"exit_code": 1, "timeout": False, "stdout": "", "stderr": row["error"]}
                attempts.append(row)
                pilot.record("attempt", case=case, arm=arm, **row)
                if post["exit_code"] == 0 and not post.get("timeout"):
                    break
            public_pass = post["exit_code"] == 0 and not post.get("timeout")
            verification = generate(meter, VERIFY_SYSTEM,
                                    "LATEST PUBLIC TEST RESULT:\n" + pilot.test_text(post), 128)
            score = wf.call("submit")
            final_source = (wf.work / "solution.py").read_text()
            replay_match = pilot.replay_score(project, hidden, final_source, score)
            assert replay_match, (case, arm, "score replay mismatch")
            edits = [event for event in wf.log if event["op"] == "edit_file" and "result" in event]
            summary = {
                "case": case, "arm": arm, "pass_final": score["hidden_pass"],
                "public_pass": public_pass, "accepted_edits": len(edits),
                "input_tokens": meter.input_tokens, "generated_tokens": meter.output_tokens,
                "decisions": meter.decisions, "tool_calls": wf.calls,
                "seconds": round(time.monotonic() - start, 2), "replay_match": replay_match,
                "final_similarity": pilot.similarity((project / "solution.py").read_text(), final_source),
            }
            pilot.record("run", **summary, diagnosis=diagnosis, attempts=attempts,
                         verification=verification, final_source=final_source, score=score,
                         tool_log=wf.log)
            print("RESULT", json.dumps(summary, sort_keys=True), flush=True)
            return summary
        finally:
            wf.close()


def main():
    assert not LOG_PATH.exists(), "probe log exists; refusing to append or overwrite"
    with LOG_PATH.open("x", encoding="utf-8") as log:
        pilot.LOG = log
        pilot.record("protocol", cases=CASES, arms=ARMS, model="Qwen3.5-0.8B BF16 greedy",
                     seed=0, context_limit=32768, max_decisions=10, max_tools=12,
                     max_generated_total=5120, available_stage_tokens=TOTAL_STAGE_ALLOWANCE,
                     allowances={"direct": [928, 768, 128],
                                 "diagnose": [160, 768, 768, 128]},
                     purpose="Development ablation of explicit diagnosis at equal total allowance; no Skill effect claim",
                     caveat="The direct arm spends its first 928 tokens in repair; the diagnosis arm splits them into 160 diagnosis and 768 repair. Stage count and actual usage differ. Old fixtures are adaptive; hidden checks are author-written or public-reused.",
                     runner_source=Path(__file__).read_text())
        backend = pilot.QwenBackend()
        backend.torch.manual_seed(0)
        results = []
        for index, case in enumerate(CASES):
            for arm in ARMS[index % 2:] + ARMS[:index % 2]:
                results.append(run_variant(backend, case, arm))
        for arm in ARMS:
            rows = [row for row in results if row["arm"] == arm]
            stats = {"arm": arm, "runs": len(rows),
                     "passes": sum(row["pass_final"] for row in rows),
                     "public_passes": sum(row["public_pass"] for row in rows),
                     "cases_with_edits": sum(row["accepted_edits"] > 0 for row in rows),
                     "accepted_edits": sum(row["accepted_edits"] for row in rows),
                     "generated_tokens": sum(row["generated_tokens"] for row in rows),
                     "input_tokens": sum(row["input_tokens"] for row in rows),
                     "tool_calls": sum(row["tool_calls"] for row in rows),
                     "seconds": round(sum(row["seconds"] for row in rows), 2)}
            pilot.record("aggregate", **stats)
            print("TOTAL", json.dumps(stats, sort_keys=True), flush=True)
        assert len(results) == 12
        pilot.record("completed", runs=12,
                     all_replays_match=all(row["replay_match"] for row in results))
        print("COMPLETED 12 runs; log=" + str(LOG_PATH), flush=True)


if __name__ == "__main__":
    main()
