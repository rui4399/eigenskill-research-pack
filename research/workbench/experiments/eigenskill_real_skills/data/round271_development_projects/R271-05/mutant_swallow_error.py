def drain(tasks, persist, acknowledge):
    results = []
    for task in tasks:
        try:
            result = persist(task)
        except RuntimeError:
            continue
        acknowledge(task['id'])
        results.append(result)
    return results
