import importlib.util
import io
from pathlib import Path

spec = importlib.util.spec_from_file_location('solution', Path('/work/solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)

cases = [[], [''], ['a,b', 'c'], ['a"b', 'x'], ['a\rb', 'z'],
         ['a\nb', 'x,y', '"'], ['雪', 'x'], ['a,\n"b', '']]
for fields in cases:
    expected = ','.join('"' + field.replace('"', '""') + '"'
                        if any(ch in field for ch in ',"\r\n') else field for field in fields)
    actual = solution.encode_row(fields)
    assert actual == expected, (fields, actual, expected)
