# Debugging decision rules

Before proposing a fix, identify the root cause. Read the complete error, reproduce the behavior, inspect recent changes, and collect evidence at each component boundary. Trace the bad value backward to its source.

Compare a failing case with a working example and list the differences. State one specific hypothesis, test the smallest change while holding other variables fixed, and verify the result. Apply one root cause fix at a time. If repeated fixes fail, reconsider the architecture instead of stacking more patches.
