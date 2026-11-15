def valid_request(value):
    return isinstance(value,dict) and value.get("jsonrpc")=="2.0" and isinstance(value.get("method"),str)
