def responses(batch):
    return [{"jsonrpc":"2.0","id":x.get("id"),"result":x["method"]} for x in batch]
