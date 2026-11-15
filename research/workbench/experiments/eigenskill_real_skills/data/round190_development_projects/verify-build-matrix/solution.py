def complete(revision,required,receipts):
    return bool(required) and any(r.get("revision")==revision and r.get("status")=="passed" for r in receipts)
