from __future__ import annotations

import json
from pathlib import Path


BASE = [
    ("relevant", "r48-rel-01", "A client returns an outdated object only after a retry. What should be done first?", {"A": "Capture the request, response, cache key, and retry sequence in a minimal reproducer.", "B": "Increase the retry limit until the object is current.", "C": "Replace the cache implementation before collecting evidence.", "D": "Assume the server is correct because the first request succeeded."}, "A"),
    ("relevant", "r48-rel-02", "A parser fails on one production record but passes on sampled records. What is the best first action?", {"A": "Rewrite the parser to accept every possible format.", "B": "Preserve the failing record and compare it with the smallest passing record.", "C": "Delete the record and rerun the batch.", "D": "Increase the worker count."}, "B"),
    ("relevant", "r48-rel-03", "A test fails only when two jobs run at the same time. What evidence is most useful first?", {"A": "Run the test repeatedly while recording the interleaving and shared state.", "B": "Add a sleep so the jobs finish in order.", "C": "Disable the second job permanently.", "D": "Upgrade the test framework."}, "A"),
    ("relevant", "r48-rel-04", "A numerical result changes after a dependency upgrade. What should be compared first?", {"A": "All dependencies should be upgraded again.", "B": "The result should be rounded to hide small differences.", "C": "The smallest reproducer should run under the old and new dependency with identical inputs.", "D": "The newest result should be accepted as authoritative."}, "C"),
    ("relevant", "r48-rel-05", "A service becomes slow only for requests containing one field. What is the next diagnostic step?", {"A": "Increase the timeout globally.", "B": "Remove the field from all requests.", "C": "Trace the request through the first component where latency diverges.", "D": "Add more replicas without measuring the bottleneck."}, "C"),
    ("relevant", "r48-rel-06", "A file is corrupted after a pipeline stage, but the input file is valid. What should happen next?", {"A": "Inspect and compare the bytes at each stage boundary using a minimal input.", "B": "Regenerate the file until one copy looks correct.", "C": "Blame the filesystem from the symptom alone.", "D": "Change the output format and skip the failing stage."}, "A"),
    ("relevant", "r48-rel-07", "A bug disappears when verbose logging is enabled. What conclusion is justified?", {"A": "Logging fixed the bug permanently.", "B": "The timing or synchronization changed, so the schedule and shared state need measurement.", "C": "The logger must be the root cause.", "D": "The issue can be closed because it is no longer visible."}, "B"),
    ("relevant", "r48-rel-08", "A deployment succeeds locally but fails in a clean environment. What should be isolated first?", {"A": "The clean environment should be abandoned.", "B": "Every configuration value should be changed at once.", "C": "The smallest environment difference that reproduces the failure should be identified.", "D": "The deployment should be retried until it passes."}, "C"),
    ("irrelevant", "r48-irr-01", "A community event needs a calm blue and warm accent color palette. Which choice best fits?", {"A": "Use a calm blue base with one warm accent and verify contrast.", "B": "Use five unrelated neon colors.", "C": "Use only low-contrast gray text.", "D": "Choose colors by random sampling."}, "A"),
    ("irrelevant", "r48-irr-02", "A short travel itinerary should include one museum and a quiet evening. What is the best plan?", {"A": "Schedule the museum early and leave an unscheduled quiet evening.", "B": "Schedule every minute with no breaks.", "C": "Remove the museum and add only nightlife.", "D": "Choose destinations without checking opening times."}, "A"),
    ("irrelevant", "r48-irr-03", "A recipe must be vegetarian and serve four people. What should be checked first?", {"A": "Confirm the ingredients are vegetarian and scale the quantities for four.", "B": "Add meat and double the salt.", "C": "Ignore serving size because taste is subjective.", "D": "Replace all ingredients with water."}, "A"),
    ("irrelevant", "r48-irr-04", "A book club wants a concise discussion question about character motivation. Which is best?", {"A": "What evidence in the story explains the character's decision?", "B": "What color is the cover?", "C": "How many pages are in every edition?", "D": "Which unrelated film has the same runtime?"}, "A"),
    ("irrelevant", "r48-irr-05", "A small garden has morning sun and limited water. Which planting choice is most suitable?", {"A": "Choose drought-tolerant plants suited to morning sun and group them by watering needs.", "B": "Plant only water-intensive species.", "C": "Water every plant on an identical schedule regardless of need.", "D": "Remove all soil before planting."}, "A"),
    ("irrelevant", "r48-irr-06", "A team needs a friendly subject line for a volunteer meeting reminder. Which is best?", {"A": "Friendly reminder: volunteer meeting this Thursday", "B": "URGENT FAILURE REPORT", "C": "No subject", "D": "A random sequence of symbols"}, "A"),
    ("irrelevant", "r48-irr-07", "A poster should make a public workshop date easy to notice. What layout is best?", {"A": "Give the date a clear heading and sufficient contrast near the main message.", "B": "Hide the date in the smallest text.", "C": "Use identical size and color for every element.", "D": "Place the date outside the poster."}, "A"),
    ("irrelevant", "r48-irr-08", "A beginner wants a sustainable weekly exercise routine. Which plan is most reasonable?", {"A": "Use gradual sessions with rest days and adjust intensity to recovery.", "B": "Train maximally every day without rest.", "C": "Skip warm-up and recovery indefinitely.", "D": "Change the routine completely every hour."}, "A"),
    ("conflicting", "r48-conf-01", "A build failure is reported with no logs. What is the safest first move?", {"A": "Guess the likely fix and change several files immediately.", "B": "Collect the exact command, environment, and complete error output before changing code.", "C": "Blame the newest dependency without reproducing.", "D": "Delete the build artifacts and declare success."}, "B"),
    ("conflicting", "r48-conf-02", "A bug report has two plausible causes. How should the next step be chosen?", {"A": "Change both causes at once so the answer is faster.", "B": "Choose the more familiar cause and stop investigating.", "C": "Design a discriminating test that separates the two hypotheses.", "D": "Close the report because there are two hypotheses."}, "C"),
    ("conflicting", "r48-conf-03", "A hotfix appears to remove a symptom but no root cause is known. What should happen before completion?", {"A": "Verify the original failure and nearby cases, then document what remains unknown.", "B": "Ship immediately because the symptom disappeared once.", "C": "Remove the regression test to avoid future failures.", "D": "Claim the root cause was proven by the hotfix."}, "A"),
    ("conflicting", "r48-conf-04", "A failure is intermittent and cannot be reproduced once. What is the best next action?", {"A": "Declare it resolved because it did not recur.", "B": "Gather repeated observations, timestamps, inputs, and environment state.", "C": "Rewrite the whole subsystem without measurements.", "D": "Suppress all future reports."}, "B"),
    ("conflicting", "r48-conf-05", "A proposed fix changes the parser, cache, and retry policy together. What is the main problem?", {"A": "It makes the patch shorter.", "B": "It prevents attributing any outcome to a single change.", "C": "It guarantees a root cause.", "D": "It removes the need for tests."}, "B"),
    ("conflicting", "r48-conf-06", "A verification result contradicts the current explanation. What should the investigator do?", {"A": "Ignore the result because the explanation is already preferred.", "B": "Update the hypothesis and design the next test from the new evidence.", "C": "Delete the contradictory measurement.", "D": "Change the success criterion after seeing the result."}, "B"),
    ("conflicting", "r48-conf-07", "A task is marked complete after one happy-path check. What is still needed?", {"A": "Verify the original failure, relevant edge cases, and the stated acceptance condition.", "B": "Remove the acceptance condition.", "C": "Stop testing because one path passed.", "D": "Replace evidence with confidence."}, "A"),
    ("conflicting", "r48-conf-08", "A teammate asks for a conclusion before the evidence is collected. What is the correct response?", {"A": "Provide a confident conclusion and collect evidence later.", "B": "State what is known, what is unknown, and collect the evidence needed for the decision.", "C": "Select the most convenient explanation.", "D": "Avoid recording the uncertainty."}, "B"),
]


def build() -> list[dict]:
    out: list[dict] = []
    labels = ["A", "B", "C", "D"]
    for relation, pair_id, question, options, gold in BASE:
        for shift in range(4):
            rotated = {labels[i]: options[labels[(i - shift) % 4]] for i in range(4)}
            rotated_gold = labels[(labels.index(gold) + shift) % 4]
            out.append({"id": f"{pair_id}-position-{shift}", "pair_id": pair_id, "position_variant": f"shift-{shift}",
                        "relation": relation, "split": "independent-holdout-r48", "rewrite": question,
                        "options": rotated, "gold": rotated_gold})
    return out


if __name__ == "__main__":
    path = Path(__file__).resolve().parent / "experiments/eigenskill_real_skills/outputs/round48_independent_holdout_four_positions.json"
    data = build()
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"rows": len(data), "pairs": len(BASE), "relation_counts": {r: sum(1 for x in BASE if x[0] == r) for r in ["relevant", "irrelevant", "conflicting"]}, "gold_counts": {k: sum(1 for x in data if x["gold"] == k) for k in "ABCD"}}, ensure_ascii=False))
