import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location('solution', Path('/work/solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)

def run(tasks, fail_at=None):
    events = []
    def persist(task):
        events.append(('persist', task['id']))
        if task['id'] == fail_at:
            raise RuntimeError('write failed')
        return task['value'] * 2
    def acknowledge(task_id):
        events.append(('ack', task_id))
    return events, persist, acknowledge

assert solution.drain([], lambda task: None, lambda task_id: None) == []
tasks = [{'id': 'a', 'value': 2}, {'id': 'b', 'value': 3}, {'id': 'c', 'value': 5}]
events, persist, acknowledge = run(tasks)
assert solution.drain(tasks, persist, acknowledge) == [4, 6, 10]
assert events == [('persist', 'a'), ('ack', 'a'), ('persist', 'b'), ('ack', 'b'), ('persist', 'c'), ('ack', 'c')]

events, persist, acknowledge = run(tasks, fail_at='b')
try:
    solution.drain(tasks, persist, acknowledge)
except RuntimeError as exc:
    assert str(exc) == 'write failed'
else:
    raise AssertionError('storage failure must propagate')
assert events == [('persist', 'a'), ('ack', 'a'), ('persist', 'b')]
