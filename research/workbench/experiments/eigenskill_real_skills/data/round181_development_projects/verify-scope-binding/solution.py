def covered(environment, required, evidence):
    return all(any(r["check"]==c and r["passed"] is True for r in evidence) for c in required)
