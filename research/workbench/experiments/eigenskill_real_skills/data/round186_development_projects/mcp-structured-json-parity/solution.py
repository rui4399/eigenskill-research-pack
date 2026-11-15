import json
def envelope(payload):
    return {"structuredContent":payload,"content":[{"type":"text","text":"OK"}]}
