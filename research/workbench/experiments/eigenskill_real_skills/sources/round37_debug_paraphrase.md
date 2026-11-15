# Investigation workflow

Start with evidence rather than a remedy. Read the failure precisely, reproduce it, and inspect what changed. In a system with several boundaries, record inputs and outputs until the first bad transition is located. Compare a working case with the failing case and isolate the difference. Write one falsifiable explanation, run the smallest controlled experiment, and check the result before changing anything else. Repair the source of the defect, verify the repair, and revisit the design if repeated repairs expose shared coupling.
