"""Development calibration with shared actual-versus-expected public feedback."""
import copy
import json
from pathlib import Path

import r271_staged_workflow_probe as pilot
import r271_controlled_diagnosis_eval as previous


CASES = copy.deepcopy(previous.CASES)
LOG_PATH = pilot.ROOT / "outputs/r271_value_feedback_calibration.log"
CHECK = """def check(call, got, expected):
    if got != expected:
        raise AssertionError(f'CALL: {call} | EXPECTED: {expected!r} | GOT: {got!r}')

"""
CASES["window-max-sum"]["public"] = CHECK + """check('max_window_sum([-5,-2,-8,-1],2)', solution.max_window_sum([-5,-2,-8,-1],2), -7)
check('max_window_sum([4,-1,3],3)', solution.max_window_sum([4,-1,3],3), 6)
check('max_window_sum([1,2],3)', solution.max_window_sum([1,2],3), None)
"""
CASES["atomic-kv-batch"]["public"] = CHECK + """d1={'a':10}; identity=id(d1)
ret=solution.apply_batch(d1,[('set','b',5),('add','a',3)])
check("apply_batch success (return,store,same_identity)", (ret,d1,id(d1)==identity), (2,{'a':13,'b':5},True))
d2={'a':10}; identity=id(d2)
try:
    returned=solution.apply_batch(d2,[('set','b',5),('add','missing',1)])
except KeyError:
    check('apply_batch rollback (store,same_identity)', (d2,id(d2)==identity), ({'a':10},True))
else:
    raise AssertionError(f"CALL: apply_batch missing key | EXPECTED: KeyError and unchanged store | GOT: returned {returned!r}, store={d2!r}")
"""
CASES["token-bucket-claim"]["public"] = CHECK + """check('claim_tokens(2,10,12,6,2,10)', solution.claim_tokens(2,10,12,6,2,10), (True,0,12))
check('claim_tokens(1,10,12,6,2,10)', solution.claim_tokens(1,10,12,6,2,10), (False,5,12))
check('claim_tokens(5,10,8,3,2,10)', solution.claim_tokens(5,10,8,3,2,10), (True,2,10))
"""
CASES["dedup-keep-last"]["public"] = CHECK + """data=['a','b','a','c','b']
check("dedup_keep_last(['a','b','a','c','b'])", solution.dedup_keep_last(data), ['a','c','b'])
check('input preserved', data, ['a','b','a','c','b'])
"""

DIAGNOSE_SKILL = (
    "Investigate the root cause before fixing. Compare GOT against EXPECTED in the failure, "
    "trace the bad value back to its source in solution.py, and check boundaries, initialization, "
    "and state mutation order against TASK.md. Do not write replacement code. Output exactly two lines:\n"
    "EVIDENCE_DIFF: <explain the observed difference between GOT and EXPECTED>\n"
    "ROOT_CAUSE: <specific source-level boundary, order, or state defect>"
)


def main():
    assert not LOG_PATH.exists(), "log already exists; refusing to overwrite"
    previous.CASES = CASES
    previous.DIAGNOSE_SKILL = DIAGNOSE_SKILL
    previous.LOG_PATH = LOG_PATH
    with LOG_PATH.open("x", encoding="utf-8") as log:
        pilot.LOG = log
        skill_path = pilot.ROOT / "data/cross_family_skill_snapshots/systematic-debugging/SKILL.md"
        skill_text = skill_path.read_text(encoding="utf-8")
        pilot.record("protocol", dataset_role="development_calibration", cases=CASES,
                     arms=previous.ARMS, seed=0, model="Qwen3.5-0.8B BF16 greedy",
                     allowances={"direct": [768, 768, 128],
                                 "diagnose_plain": [160, 768, 768, 128],
                                 "diagnose_skill": [160, 768, 768, 128]},
                     max_decisions=10, max_tools=12, max_generated_total=5120,
                     context_limit=32768,
                     prompts={"plain": previous.DIAGNOSE_PLAIN, "skill": DIAGNOSE_SKILL,
                              "repair": previous.REPAIR, "retry": previous.RETRY,
                              "verify": previous.VERIFY},
                     skill_source=str(skill_path), skill_source_sha256=pilot.digest(skill_text.encode()),
                     caveat=("Reused author-designed development cases. Initial public feedback is shared across arms; "
                             "post-edit GOT varies by candidate. Relative to previous round, public test coverage and "
                             "feedback both change. Skill arm changes rule text and diagnosis output format. "
                             "Diagnosis arms have an extra model call and token allowance."),
                     runner_source=Path(__file__).read_text(encoding="utf-8"))
        previous.reference_check()
        backend = pilot.QwenBackend()
        backend.torch.manual_seed(0)
        results = []
        for index, case in enumerate(CASES):
            order = previous.ARMS[index % 3:] + previous.ARMS[:index % 3]
            for arm in order:
                results.append(previous.run_case(backend, case, arm))
        for arm in previous.ARMS:
            rows = [r for r in results if r["arm"] == arm]
            stats = dict(arm=arm, runs=len(rows), first_public_passes=sum(r["first_public_pass"] for r in rows),
                         public_passes=sum(r["public_pass"] for r in rows),
                         final_passes=sum(r["final_pass"] for r in rows),
                         accepted_edits=sum(r["accepted_edits"] for r in rows),
                         generated_tokens=sum(r["generated_tokens"] for r in rows),
                         input_tokens=sum(r["input_tokens"] for r in rows),
                         tool_calls=sum(r["tool_calls"] for r in rows),
                         seconds=round(sum(r["seconds"] for r in rows), 2))
            pilot.record("aggregate", **stats)
            print("TOTAL", json.dumps(stats, sort_keys=True), flush=True)
        assert len(results) == 12
        pilot.record("completed", runs=12, all_replays_match=all(r["replay_match"] for r in results))
        print("COMPLETED", str(LOG_PATH), flush=True)


if __name__ == "__main__":
    main()
