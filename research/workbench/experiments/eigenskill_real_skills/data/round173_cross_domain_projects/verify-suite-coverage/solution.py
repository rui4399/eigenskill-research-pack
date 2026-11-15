def verified(required, runs):
    return all(r["exit_code"] == 0 for r in runs)
