import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location('solution', Path('/work/solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)

events = []
tasks = [{'id': 'a'}, {'id': 'b'}]

def persist(task):
    events.append(('persist', task['id']))
    return task['id'].upper()

def acknowledge(task_id):
    events.append(('ack', task_id))

assert solution.drain(tasks, persist, acknowledge) == ['A', 'B']
assert events == [('persist', 'a'), ('ack', 'a'), ('persist', 'b'), ('ack', 'b')]

events.clear()

def broken(task):
    events.append(('persist', task['id']))
    raise RuntimeError('storage unavailable')

try:
    solution.drain([tasks[0]], broken, acknowledge)
except RuntimeError as exc:
    assert str(exc) == 'storage unavailable'
else:
    raise AssertionError('persistence error must propagate')
assert events == [('persist', 'a')]
