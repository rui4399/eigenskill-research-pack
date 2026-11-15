"""Four new development tasks, three diagnosis arms, one consolidated log."""
import json
import tempfile
import time
from pathlib import Path

import r271_staged_workflow_probe as pilot

ARMS = ("direct", "diagnose_plain", "diagnose_skill")
LOG_PATH = pilot.ROOT / "outputs/r271_controlled_diagnosis_eval.log"
CASES = {
    "window-max-sum": {
        "task": "Repair max_window_sum(nums, k): maximum contiguous length-k sum for integers, including negative values. Return None if k <= 0 or k > len(nums). Do not mutate nums.",
        "buggy": """def max_window_sum(nums, k):
    if k <= 0 or k >= len(nums):
        return None
    best = 0
    current = sum(nums[:k])
    for i in range(k, len(nums)):
        current += nums[i] - nums[i - k]
        if current > best:
            best = current
    return best
""",
        "gold": """def max_window_sum(nums, k):
    if k <= 0 or k > len(nums):
        return None
    current = sum(nums[:k])
    best = current
    for i in range(k, len(nums)):
        current += nums[i] - nums[i - k]
        if current > best:
            best = current
    return best
""",
        "public": """assert solution.max_window_sum([-5,-2,-8,-1],2)==-7
assert solution.max_window_sum([4,-1,3],3)==6
assert solution.max_window_sum([1,2],3) is None
""",
        "hidden": """a=[-10,-3,-4,-20]
assert solution.max_window_sum(a,2)==-7 and a==[-10,-3,-4,-20]
assert solution.max_window_sum([-9],1)==-9
assert solution.max_window_sum([5,1,-2,8,3],3)==9
assert solution.max_window_sum([1,2],0) is None
""",
    },
    "atomic-kv-batch": {
        "task": "Repair apply_batch(store, ops). Ops are (op,key,val) tuples: set assigns, add increments an existing key (missing raises KeyError), del deletes an existing key (missing raises KeyError), other op raises ValueError. The whole batch is atomic on any exception. On success mutate the original dict in place, preserve identity, return len(ops).",
        "buggy": """def apply_batch(store, ops):
    for op, key, val in ops:
        if op == 'set':
            store[key] = val
        elif op == 'add':
            store[key] = store.get(key, 0) + val
        elif op == 'del':
            del store[key]
        else:
            raise ValueError(op)
    return len(ops)
""",
        "gold": """def apply_batch(store, ops):
    staged = dict(store)
    for op, key, val in ops:
        if op == 'set':
            staged[key] = val
        elif op == 'add':
            if key not in staged:
                raise KeyError(key)
            staged[key] += val
        elif op == 'del':
            if key not in staged:
                raise KeyError(key)
            del staged[key]
        else:
            raise ValueError(op)
    store.clear()
    store.update(staged)
    return len(ops)
""",
        "public": """d={'a':10}; identity=id(d)
try:
    solution.apply_batch(d,[('set','b',5),('add','missing',1)])
    assert False
except KeyError:
    pass
assert d=={'a':10} and id(d)==identity
""",
        "hidden": """d={'x':1,'y':2}; identity=id(d)
assert solution.apply_batch(d,[('add','x',5),('del','y',0),('set','z',9)])==3
assert d=={'x':6,'z':9} and id(d)==identity
try:
    solution.apply_batch(d,[('set','x',99),('del','absent',0)])
    assert False
except KeyError:
    assert d=={'x':6,'z':9} and id(d)==identity
""",
    },
    "token-bucket-claim": {
        "task": "Repair claim_tokens(tokens,last_time,now,cost,rate,capacity). All integers: rate>=0, capacity>0, 0<=tokens<=capacity, cost>0. If now<last_time, no time passes and updated_time=last_time; otherwise refill (now-last_time)*rate, cap at capacity, updated_time=now. If available>=cost return (True,available-cost,updated_time); otherwise return (False,available,updated_time), without deducting cost.",
        "buggy": """def claim_tokens(tokens, last_time, now, cost, rate, capacity):
    elapsed = max(0, now - last_time)
    available = min(capacity, tokens + elapsed * rate)
    if available > cost:
        return (True, available - cost, now)
    return (False, tokens, last_time)
""",
        "gold": """def claim_tokens(tokens, last_time, now, cost, rate, capacity):
    if now < last_time:
        updated_time = last_time
        available = tokens
    else:
        updated_time = now
        available = min(capacity, tokens + (now - last_time) * rate)
    if available >= cost:
        return (True, available - cost, updated_time)
    return (False, available, updated_time)
""",
        "public": """assert solution.claim_tokens(2,10,12,6,2,10)==(True,0,12)
assert solution.claim_tokens(1,10,12,6,2,10)==(False,5,12)
assert solution.claim_tokens(5,10,8,3,2,10)==(True,2,10)
""",
        "hidden": """assert solution.claim_tokens(0,0,5,10,2,10)==(True,0,5)
assert solution.claim_tokens(3,5,7,10,2,8)==(False,7,7)
assert solution.claim_tokens(4,20,15,5,3,10)==(False,4,20)
""",
    },
    "dedup-keep-last": {
        "task": "Repair dedup_keep_last(items). Return a new list with each hashable element once, ordered by the index of its LAST occurrence in items. Do not mutate items.",
        "buggy": """def dedup_keep_last(items):
    seen = set()
    result = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result
""",
        "gold": """def dedup_keep_last(items):
    seen = set()
    result = []
    for item in reversed(items):
        if item not in seen:
            seen.add(item)
            result.append(item)
    result.reverse()
    return result
""",
        "public": """data=['a','b','a','c','b']
assert solution.dedup_keep_last(data)==['a','c','b']
assert data==['a','b','a','c','b']
""",
        "hidden": """src=[1,2,1,3,2,1]
assert solution.dedup_keep_last(src)==[3,2,1]
assert src==[1,2,1,3,2,1]
assert solution.dedup_keep_last([])==[]
""",
    },
}

DIAGNOSE_PLAIN = pilot.STAGE_SYSTEM["diagnose"]
DIAGNOSE_SKILL = (
    "Investigate the root cause before fixing. Read the failure and trace the bad value to its source; "
    "compare the code to the task contract, including comparison boundaries, mutation order and units. "
    "State a specific, testable hypothesis grounded in the source. Output exactly three lines: "
    "BUGGY_LINE: <copy one exact source line>; ROOT_CAUSE: <why it violates the contract>; "
    "FIXED_LINE: <replacement Python line>. No code block or tools."
)
REPAIR = ("Produce one complete Python code block containing only corrected solution.py source. "
          "Preserve the public API. Do not add tests or import tests in solution.py.")
RETRY = ("The previous candidate failed. Produce one complete Python code block with a substantive "
         "correction to solution.py. Do not add tests or import tests in solution.py.")
VERIFY = pilot.STAGE_SYSTEM["verify"]


def make_case(folder, name):
    spec = CASES[name]
    project = folder / "project"
    project.mkdir()
    hidden = folder / "hidden.py"
    (project / "TASK.md").write_text(spec["task"] + "\n", encoding="utf-8")
    (project / "solution.py").write_text(spec["buggy"], encoding="utf-8")
    (project / "public_tests.py").write_text(pilot.IMPORT + spec["public"], encoding="utf-8")
    hidden.write_text(pilot.IMPORT + spec["hidden"], encoding="utf-8")
    return project, hidden


def reference_check():
    for name, spec in CASES.items():
        for variant, expected in (("buggy", False), ("gold", True)):
            with tempfile.TemporaryDirectory(prefix="r271-reference-") as temp:
                project, hidden = make_case(Path(temp), name)
                if variant == "gold":
                    (project / "solution.py").write_text(spec["gold"], encoding="utf-8")
                wf = pilot.workflow(project, hidden)
                try:
                    public = wf.call("run_public_tests")
                    score = wf.call("submit")
                    assert (public["exit_code"] == 0) == expected, (name, variant, public)
                    assert score["hidden_pass"] == expected, (name, variant, score)
                    pilot.record("reference", case=name, variant=variant, public=public, score=score)
                finally:
                    wf.close()


def generate(meter, system, user, allowance):
    return meter.generate([{"role": "system", "content": system},
                           {"role": "user", "content": user}], allowance)[0]


def run_case(backend, case, arm):
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="r271-3arm-") as temp:
        project, hidden = make_case(Path(temp), case)
        wf = pilot.workflow(project, hidden)
        meter = pilot.MeteredBackend(backend, case, arm)
        try:
            task = wf.call("read_file", path="TASK.md")["content"]
            initial = wf.call("read_file", path="solution.py")
            last_test = wf.call("run_public_tests")
            context = (f"TASK.md:\n{task}\nsolution.py:\n{initial['content']}\n"
                       f"PUBLIC TEST RESULT:\n{pilot.test_text(last_test)}")
            diagnosis = None
            if arm != "direct":
                system = DIAGNOSE_SKILL if arm == "diagnose_skill" else DIAGNOSE_PLAIN
                diagnosis = generate(meter, system, context, 160)
            current = initial
            last_edit_error = None
            attempts = []
            for index in range(2):
                if index == 0:
                    user = context + (("\n\n" + diagnosis) if diagnosis is not None else "")
                    user += "\n\nOutput corrected solution.py in one ```python code block."
                    system = REPAIR
                else:
                    user = (f"TASK.md:\n{task}\nCURRENT solution.py:\n{current['content']}\n"
                            f"LATEST PUBLIC TEST RESULT:\n{pilot.test_text(last_test)}\n")
                    if last_edit_error:
                        user += f"PREVIOUS EDIT REJECTED: {last_edit_error}\n"
                    user += "Output substantively corrected solution.py in one ```python code block."
                    system = RETRY
                raw = generate(meter, system, user, 768)
                attempt = {"number": index + 1, "edit_accepted": False}
                try:
                    candidate = pilot.code_block(raw)
                    sim = pilot.similarity(current["content"], candidate)
                    attempt.update(candidate=candidate, versus_current=sim)
                    if sim["strip_identical"] or sim["ast_identical"]:
                        raise ValueError("IDENTICAL_CODE_OR_AST")
                    edit = wf.call("edit_file", path="solution.py", mode="overwrite",
                                   expected_revision=current["revision"], content=candidate)
                    current = wf.call("read_file", path="solution.py")
                    assert current["content"] == candidate and current["sha256"] == edit["after_sha256"]
                    last_test = wf.call("run_public_tests")
                    assert last_test["revision"] == edit["revision"]
                    attempt.update(edit_accepted=True, edit=edit, persistent_read=current,
                                   public=last_test)
                    last_edit_error = None
                except (ValueError, KeyError, AssertionError) as exc:
                    last_edit_error = f"{type(exc).__name__}: {exc}"
                    attempt["error"] = last_edit_error
                attempts.append(attempt)
                pilot.record("attempt", case=case, arm=arm, **attempt)
                if attempt["edit_accepted"] and last_test["exit_code"] == 0 and not last_test.get("timeout"):
                    break
            verification = generate(meter, VERIFY,
                                    "LATEST PUBLIC TEST RESULT:\n" + pilot.test_text(last_test), 128)
            score = wf.call("submit")
            final_source = (wf.work / "solution.py").read_text(encoding="utf-8")
            replay = pilot.replay_score(project, hidden, final_source, score)
            assert replay, (case, arm, "replay mismatch")
            first = attempts[0]
            summary = dict(case=case, arm=arm, first_public_pass=bool(first.get("public", {}).get("exit_code") == 0),
                           public_pass=last_test["exit_code"] == 0 and not last_test.get("timeout"),
                           final_pass=score["hidden_pass"], accepted_edits=sum(a["edit_accepted"] for a in attempts),
                           generated_tokens=meter.output_tokens, input_tokens=meter.input_tokens,
                           decisions=meter.decisions, tool_calls=wf.calls,
                           seconds=round(time.monotonic() - started, 2), replay_match=replay)
            pilot.record("run", **summary, diagnosis=diagnosis, attempts=attempts,
                         verification=verification, score=score, final_source=final_source, tool_log=wf.log)
            print("RESULT", json.dumps(summary, sort_keys=True), flush=True)
            return summary
        finally:
            wf.close()


def main():
    assert not LOG_PATH.exists(), "log already exists; refusing to overwrite"
    with LOG_PATH.open("x", encoding="utf-8") as log:
        pilot.LOG = log
        skill_path = pilot.ROOT / "data/cross_family_skill_snapshots/systematic-debugging/SKILL.md"
        skill_text = skill_path.read_text(encoding="utf-8")
        pilot.record("protocol", cases=CASES, arms=ARMS, seed=0, model="Qwen3.5-0.8B BF16 greedy",
                     allowances={"direct": [768, 768, 128], "diagnose_plain": [160, 768, 768, 128],
                                 "diagnose_skill": [160, 768, 768, 128]},
                     max_decisions=10, max_tools=12, max_generated_total=5120, context_limit=32768,
                     prompts=dict(diagnose_plain=DIAGNOSE_PLAIN, diagnose_skill=DIAGNOSE_SKILL,
                                  repair=REPAIR, retry=RETRY, verify=VERIFY),
                     skill_source=str(skill_path), skill_source_sha256=pilot.digest(skill_text.encode()),
                     skill_interpretation="Checklist and line anchors are author operationalization, not verbatim Skill claims",
                     caveat="Adaptive author-built development tasks, no independent review. Skill arm also changes output schema and has more prompt text; it does not isolate Skill semantics. Diagnosis arms have an additional model call and 160-token allowance.",
                     runner_source=Path(__file__).read_text(encoding="utf-8"))
        reference_check()
        backend = pilot.QwenBackend()
        backend.torch.manual_seed(0)
        results = []
        for index, case in enumerate(CASES):
            order = ARMS[index % 3:] + ARMS[:index % 3]
            for arm in order:
                results.append(run_case(backend, case, arm))
        for arm in ARMS:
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
