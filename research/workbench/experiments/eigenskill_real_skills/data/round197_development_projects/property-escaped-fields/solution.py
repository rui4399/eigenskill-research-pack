def encode(fields):
    return "|".join(fields)
def decode(text):
    return text.split("|")
