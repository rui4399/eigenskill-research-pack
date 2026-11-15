def encode_row(fields):
    return ','.join('"' + field + '"' if ',' in field else field for field in fields)
