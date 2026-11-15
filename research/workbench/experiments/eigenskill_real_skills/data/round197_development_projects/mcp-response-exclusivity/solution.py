def valid_response(message):
    return isinstance(message,dict) and message.get("jsonrpc")=="2.0" and ("result" in message or "error" in message)
