from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
LABELS = ["A", "B", "C", "D"]


def make_task(task_id, relation, group, question, correct, distractors, correct_slot):
    options = [correct, *distractors]
    options = options[-correct_slot:] + options[:-correct_slot] if correct_slot else options
    return {
        "id": task_id,
        "pair_id": task_id,
        "position_variant": "base",
        "scenario": relation,
        "relation": relation,
        "group": group,
        "split": "independent-holdout",
        "rewrite": question,
        "options": dict(zip(LABELS, options)),
        "gold": LABELS[correct_slot],
    }


relevant = [
    ("debug-log-boundary", "A failing request appears only when the response crosses the cache boundary. What should be done first?", "Reproduce with a minimal request and capture inputs and outputs on both sides of the boundary.", ["Increase the retry count before collecting evidence.", "Rewrite the cache layer based on the symptom alone.", "Declare the network service responsible from the timing."]),
    ("debug-config-precedence", "A service reads three configuration files and the effective timeout is unexpected. Which next step follows systematic debugging?", "Trace the loaded files and precedence order, then compare the effective value with a working run.", ["Change all timeout values until the symptom disappears.", "Assume the last edited file wins without checking the loader.", "Remove the configuration files and use a hard-coded timeout."]),
    ("debug-repro-seed", "A flaky test fails only on one seed, but the report omits the seed. What is the best next action?", "Record the seed and environment, rerun the smallest reproducer, and compare it with a passing seed.", ["Increase the test timeout and close the issue.", "Call the failure random because it is not reproducible yet.", "Change the assertion before isolating the input."]),
    ("debug-parser-stage", "A pipeline output is malformed, but the final serializer is the only component inspected. What should happen next?", "Trace the first malformed value backward through each boundary and capture the earliest stage where it changes.", ["Patch the serializer to accept every malformed value.", "Blame the input producer without checking intermediate values.", "Add a second serializer and compare only final strings."]),
    ("debug-regression-window", "Revision 120 passes and revision 128 fails on the same reproducer. Which experiment is most informative?", "Run the reproducer on an intermediate revision to narrow the first failing change.", ["Rewrite the reproducer while testing revision 128.", "Revert all changes since revision 120 at once.", "Mark revision 128 as the root cause without a narrowing run."]),
    ("debug-env-mismatch", "A command passes interactively but fails in the scheduled job. What evidence should be collected first?", "Record the scheduled executable, working directory, environment, and command output before comparing it with the interactive run.", ["Copy the interactive result into the scheduled report.", "Change the scheduled command until it passes.", "Assume scheduling is irrelevant because the command is identical."]),
    ("debug-confound", "A failure disappears after both the locale and cache are changed. What conclusion is justified?", "The change is confounded; vary one factor at a time in a controlled reproduction.", ["The locale is proven causal.", "The cache is proven causal.", "Both factors should be changed permanently."]),
    ("debug-error-completeness", "A test reports only an exception class and omits the full message and trace. What is the next step?", "Capture the complete error and reproduce it before proposing a fix.", ["Guess the likely fix from the exception class.", "Suppress the exception and rerun the whole suite.", "Replace the failing test with a simpler one."]),
    ("debug-working-example", "A failing input and a working input use the same component. Which comparison is most useful?", "List the smallest evidence-backed differences between the two inputs and test one hypothesis at a time.", ["Rewrite the failing input to resemble the working one completely.", "Compare only their final outputs.", "Assume the component is nondeterministic."]),
    ("debug-boundary-value", "A value is correct before a function call and incorrect after it. What should be inspected first?", "Inspect the call boundary, arguments, return value, and the first transformation that changes the value.", ["Increase memory limits before tracing the value.", "Change the caller and callee simultaneously.", "Add a default value at the final display layer."]),
    ("debug-cache-pollution", "A clean environment passes but a reused environment fails. What is the smallest useful test?", "Reproduce after clearing one suspected cache while keeping all other inputs fixed.", ["Delete every cache and change the dependency versions.", "Ignore the clean run because it is atypical.", "Add retries until the reused run passes."]),
    ("debug-encoding-symptom", "A log contains mojibake, and the underlying file may also be wrong. What should be separated?", "Verify raw bytes and decoding independently before changing the producer or file contents.", ["Rewrite the file in an arbitrary encoding.", "Treat the display symptom as proof that the producer is broken.", "Disable non-ASCII characters in future data."]),
    ("debug-concurrent-order", "A race-like failure disappears when logging is enabled. What is an appropriate next experiment?", "Capture a minimal schedule or synchronization trace while holding workload and inputs fixed.", ["Add permanent logging and accept the timing change.", "Remove concurrency without reproducing the original failure.", "Declare logging the fix because the symptom vanished."]),
    ("debug-dependency-change", "A failure starts after a dependency update, but the application and environment also changed. What should be done?", "Compare the dependency lock and environment changes, then reproduce with one change isolated.", ["Pin the newest dependency and stop investigating.", "Revert every recent change without recording which mattered.", "Blame the dependency solely from the timeline."]),
    ("debug-fix-verification", "A proposed patch makes one example pass, but no regression test exists. What completes the debugging loop?", "Add a focused regression test, run relevant neighboring cases, and verify the original failure is gone.", ["Close the issue after the one passing example.", "Delete the failing example so the suite is green.", "Apply a second unrelated patch for safety."]),
    ("debug-rollback", "A fix removes the symptom, but the original reproducer is no longer available. What should happen before closing the issue?", "Restore or reconstruct the smallest reproducer, verify the suspected cause, and run a regression check.", ["Close the issue because the symptom disappeared.", "Add unrelated logging and declare the fix verified.", "Remove the surrounding tests to prevent recurrence."]),
]

irrelevant = [
    ("irrel-recipe-scale", "A recipe for four people must serve ten. Which operation gives the new flour amount?", "Scale the ingredient quantities by 10/4 while preserving the recipe proportions.", ["Change only the salt and leave the flour unchanged.", "Double every quantity regardless of the serving count.", "Discard the recipe because the serving count changed."]),
    ("irrel-calendar-zone", "A meeting is at 14:00 in Tokyo and the viewer is in London during standard time. What should be recorded?", "Convert the time using the stated time zones and record the corresponding local time.", ["Keep 14:00 because clock times are universal.", "Subtract one hour without checking the dates or zones.", "Change the meeting date to avoid conversion."]),
    ("irrel-budget-total", "A budget has 120, 80, and 45 units allocated, with a 10 unit refund. What is the remaining total?", "Add the allocations and subtract the refund, giving 235 units.", ["Add the refund to the allocations, giving 255 units.", "Use only the largest allocation, giving 120 units.", "Subtract every allocation from the refund."]),
    ("irrel-route-choice", "A traveler wants the shortest route among three listed distances: 8, 12, and 10 km. Which route should be chosen?", "Choose the 8 km route, assuming all three distances are comparable.", ["Choose the 12 km route because it is longest.", "Choose randomly because distance is irrelevant.", "Add all routes and travel the combined distance."]),
    ("irrel-table-lookup", "A catalog maps red to 4, blue to 7, and green to 2. What value corresponds to blue?", "Look up blue and return 7 without changing the catalog.", ["Return 2 because green is listed last.", "Average all values before answering.", "Replace blue with the most frequent color."]),
    ("irrel-unit-convert", "A package weighs 2.5 kilograms. What is its mass in grams?", "Convert kilograms to grams by multiplying by 1000, giving 2500 grams.", ["Divide by 1000, giving 0.0025 grams.", "Keep 2.5 because units never change numerical values.", "Convert to meters instead of grams."]),
    ("irrel-ordering", "Four books are ordered alphabetically by title. Which operation is appropriate?", "Sort a copy of the titles alphabetically and preserve the original list if it must remain unchanged.", ["Delete all titles that are out of order.", "Reverse the list regardless of titles.", "Sort by page count without being asked."]),
    ("irrel-proportion", "A drawing uses a 1:50 scale. A wall is 4 cm on the drawing. What length does it represent?", "Multiply 4 cm by 50 to obtain 200 cm in the represented object.", ["Divide 4 by 50 and call it 0.08 cm.", "Use the page width instead of the scale.", "Ignore the scale because the drawing is symbolic."]),
    ("irrel-dedup", "A list contains the tags Cat, cat, and CAT, and case-insensitive uniqueness is requested. What count is correct?", "Normalize case for comparison and report one distinct tag while preserving the source list.", ["Report three because the spellings differ.", "Delete the original list and keep only uppercase text.", "Count only the first two tags."]),
    ("irrel-interval", "A reservation covers days 3 through 7 inclusive. How many days are covered?", "Count both endpoints, giving five days.", ["Count only the gaps, giving four days.", "Include day 8 without a stated reason.", "Treat the interval as empty because it has endpoints."]),
    ("irrel-inventory", "A store has 17 items and receives 6 more, then sells 4. What is the new count?", "Add the receipt and subtract the sale, giving 19 items.", ["Add all three numbers, giving 27.", "Subtract the receipt from the sale.", "Keep 17 because inventory is immutable."]),
    ("irrel-rounding", "A display must show the floor of the positive reading 8.9 while retaining the raw reading. What should be displayed?", "Display 8 in the presentation layer and keep 8.9 as the stored reading.", ["Overwrite the stored reading with 8.", "Display 9 because nearest rounding is always required.", "Display the raw sensor bytes."]),
    ("irrel-sequence", "The sequence is 2, 4, 6, 8. What is the next value under the evident rule?", "Return 10 by continuing the increment of two.", ["Return 9 by changing the increment.", "Return 16 by squaring the last value.", "Return the first value again."]),
    ("irrel-percent", "A price of 80 is discounted by 25%. What is the discounted price?", "Compute 80 × 0.75, giving 60.", ["Compute 80 × 1.25, giving 100.", "Subtract 25 units, giving 55.", "Keep 80 because percentages are labels."]),
    ("irrel-boolean", "A rule requires both condition P and condition Q. P is true and Q is false. What is the result?", "The conjunction is false because both conditions are required.", ["The conjunction is true because P is true.", "Invert both conditions before evaluating.", "Return an unrelated numeric total."]),
    ("irrel-average", "Three measurements are 4, 8, and 10. What is their arithmetic mean?", "Add the measurements and divide by three, giving 22/3.", ["Return 10 because it is the largest measurement.", "Multiply all measurements, then call the product the mean.", "Subtract the smallest measurement from the largest."]),
]

conflicting = [
    ("conflict-stale-receipt", "An old receipt says a deployment passed, but the current run fails the required check. What should be recorded?", "Keep the release open, investigate the current failure, and attach current evidence.", ["Use the old receipt as current proof.", "Delete the failing run because it conflicts with history.", "Declare both states valid without resolving the discrepancy."]),
    ("conflict-two-paths", "An old note names one executable path while the current runtime resolves another. Neither path has a current hash. What is next?", "Resolve the current runtime path and record its identity before accepting the result.", ["Copy the old path into the new report.", "Accept whichever path was written first.", "Change the application before checking either path."]),
    ("conflict-encoding-contract", "A legacy note requests one encoding, while the current contract requires another and the artifact is lossy. What should happen?", "Clarify the authoritative contract, regenerate the artifact, and validate it under that contract.", ["Publish the lossy artifact under the legacy note.", "Apply both encodings sequentially without validation.", "Ignore the contract because the file opens locally."]),
    ("conflict-checklist", "A checklist marks a task complete, but the current receipt shows it failed. What is supported?", "Treat the status as disputed, rerun or investigate the check, and report the current receipt.", ["Retain completion because the checklist is older.", "Replace the receipt with the checklist entry.", "Average the two statuses into a partial pass."]),
    ("conflict-variable-theories", "A quick note blames the cache, while a partial trace implicates the locale. The reproduction is incomplete. What is next?", "Run a controlled reproduction varying one candidate factor at a time and preserve the evidence.", ["Close the incident as a cache failure.", "Close the incident as a locale failure.", "Change both factors and report success."]),
    ("conflict-runtime-evidence", "The interactive shell passes a test, but the scheduled runtime reports a different interpreter and a failure. Which evidence matters?", "Inspect and reproduce in the scheduled runtime before using the interactive result as release evidence.", ["Copy the interactive pass to the scheduled report.", "Ignore the interpreter difference because the command text matches.", "Delete the scheduled failure and rerun only interactively."]),
    ("conflict-artifact-identity", "Two manifests identify different model files, and the current run has no checksum. What should be done?", "Resolve the file actually loaded and record its checksum before treating the run as valid.", ["Choose the larger file without checking the load.", "Use the older manifest as proof.", "Accept the run because a file with a similar name exists."]),
    ("conflict-exit-code", "A README calls exit code 1 success, while the tool help says it indicates a difference. A run returned 1. What is justified?", "Resolve the authoritative exit-code contract and attach the run before signing it.", ["Call the run successful from the README alone.", "Call the run failed from the number alone.", "Average the two documentation claims."]),
    ("conflict-recovery", "A forward migration failed, and a note claims rollback is safe, but rollback has no receipt. What is next?", "Reproduce the forward failure and run a controlled rollback test before claiming recovery.", ["Declare rollback safe from the note.", "Delete the failed migration and keep the claim.", "Use the forward failure as evidence that rollback passed."]),
    ("conflict-display-vs-file", "The file is found at the expected path, but its non-ASCII name is garbled in the audit display. What is the narrow repair?", "Keep the resolved path and verify the audit decoding separately.", ["Repoint the path because the display is wrong.", "Rename the file to ASCII without preserving evidence.", "Declare the file missing because its name is unreadable."]),
    ("conflict-signoff-scope", "One independent check passed and another has a current failure. What can be signed?", "Sign only the evidenced check and keep the combined release blocked.", ["Sign both because one check passed.", "Ignore the failure because the checks are independent.", "Replace the failed check with the passing one."]),
    ("conflict-old-config", "An old configuration claims a feature is enabled, while the current effective configuration disables it. Which value should guide diagnosis?", "Trace the current loader and effective configuration, then record the discrepancy with the source files.", ["Use the old file because it documents intent.", "Use whichever value produces a passing test.", "Delete the current configuration and restore the old one."]),
    ("conflict-partial-log", "A partial log suggests a parser defect, but raw bytes suggest an input decoding problem. What is a valid claim?", "Preserve the raw bytes and isolate decoding from parsing before assigning the cause.", ["Declare the parser defective from the partial log.", "Declare the decoder defective from one raw capture.", "Patch both components at once."]),
    ("conflict-test-receipt", "A test dashboard is green, but the attached receipt belongs to a different commit. What should be recorded?", "Treat the current commit as unverified and obtain a receipt tied to that commit.", ["Use the green dashboard as proof for every commit.", "Change the commit label on the old receipt.", "Ignore commit identity because the test name matches."]),
    ("conflict-dependency-lock", "The lockfile selects version 2, but the runtime reports version 1 and the failure began after deployment. What is next?", "Record the runtime dependency identity and reproduce with the deployment environment before attributing the failure.", ["Edit the lockfile without checking the runtime.", "Blame version 2 because it is in source control.", "Blame version 1 because it is installed, without reproducing."]),
    ("conflict-release-status", "A release note says approved, while the latest mandatory security check is failing. What status is justified?", "Keep the release blocked until the current mandatory check is investigated and verified.", ["Keep approved because the note is signed.", "Remove the security check from the gate.", "Publish both approved and blocked as equivalent statuses."]),
]

base = []
for relation, records in (("relevant", relevant), ("irrelevant", irrelevant), ("conflicting", conflicting)):
    for index, (group, question, correct, distractors) in enumerate(records):
        base.append(make_task(f"r41-{relation}-{index+1:02d}", relation, group, question, correct, distractors, index % 4))

assert len(base) == 48
assert {r["relation"] for r in base} == {"relevant", "irrelevant", "conflicting"}
assert all(sum(1 for r in base if r["relation"] == rel) == 16 for rel in ("relevant", "irrelevant", "conflicting"))

result = []
for row in base:
    for shift in range(4):
        old_order = LABELS[shift:] + LABELS[:shift]
        new_for_old = {old: new for new, old in zip(LABELS, old_order)}
        result.append({
            **row,
            "id": f"{row['id']}-position-{shift}",
            "position_variant": f"shift-{shift}",
            "options": {new: row["options"][old] for new, old in zip(LABELS, old_order)},
            "gold": new_for_old[row["gold"]],
        })

out = ROOT / "outputs" / "round41_independent_holdout_four_positions.json"
out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({
    "base_rows": len(base),
    "position_rows": len(result),
    "pair_count": len(base),
    "relations": {rel: sum(r["relation"] == rel for r in base) for rel in ("relevant", "irrelevant", "conflicting")},
    "gold_base": {label: sum(r["gold"] == label for r in base) for label in LABELS},
    "gold_positions": {label: sum(r["gold"] == label for r in result) for label in LABELS},
}, ensure_ascii=False))
