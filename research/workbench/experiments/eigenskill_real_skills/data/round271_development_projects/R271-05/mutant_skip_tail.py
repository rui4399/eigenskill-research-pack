def drain(tasks, persist, acknowledge):
    results = []
    for task in tasks[:2]:
        result = persist(task)
        acknowledge(task['id'])
        results.append(result)
    return results
