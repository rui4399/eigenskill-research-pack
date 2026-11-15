def encode_row(fields):
    def encode(field):
        if any(ch in field for ch in ',"\r\n'):
            return '"' + field.replace('"', '""') + '"'
        return field
    return ','.join(encode(field) for field in fields)
