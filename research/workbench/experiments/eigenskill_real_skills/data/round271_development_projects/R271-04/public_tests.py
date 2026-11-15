import csv
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location('solution', Path('/work/solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)

for fields in (['plain', 'two'], ['comma,here', 'quote"here'], ['line\nbreak', 'x']):
    text = solution.encode_row(fields)
    assert list(csv.reader([text])) == [fields]
    assert text == ','.join('"' + field.replace('"', '""') + '"'
                            if any(ch in field for ch in ',"\r\n') else field for field in fields)
