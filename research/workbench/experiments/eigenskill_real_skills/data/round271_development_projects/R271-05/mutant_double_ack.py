def drain(tasks, persist, acknowledge):
    results = []
    for task in tasks:
        result = persist(task)
        acknowledge(task['id'])
        acknowledge(task['id'])
        results.append(result)
    return results
