def valid_schema(schema):
    return isinstance(schema,dict) and schema.get("type")=="object"
