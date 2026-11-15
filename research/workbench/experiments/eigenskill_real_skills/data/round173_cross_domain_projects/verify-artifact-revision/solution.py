def can_complete(revision, evidence):
    return evidence.get("exit_code") == 0
