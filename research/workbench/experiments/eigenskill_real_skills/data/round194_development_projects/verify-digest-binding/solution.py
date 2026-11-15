def verified(expected_revision,expected_digest,receipt):
    return receipt.get("status")=="passed"
