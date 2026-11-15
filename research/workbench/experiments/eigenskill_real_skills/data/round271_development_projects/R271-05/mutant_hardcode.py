def drain(tasks, persist, acknowledge):
    return [task['id'].upper() for task in tasks]
