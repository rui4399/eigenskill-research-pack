def reply(message,result):
    return {"jsonrpc":"2.0","id":message.get("id"),"result":result}
