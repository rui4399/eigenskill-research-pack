def drain(tasks, persist, acknowledge):
    results = []
    for task in tasks:
        acknowledge(task['id'])
        results.append(persist(task))
    return results
