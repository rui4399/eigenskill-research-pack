def text_blocks(result):
    return list({b["text"] for b in result["content"] if b.get("type")=="text" and b.get("text")})
