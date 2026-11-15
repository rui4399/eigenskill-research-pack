def request_id(message):
    return (True,message["id"]) if message.get("id") else (False,None)
