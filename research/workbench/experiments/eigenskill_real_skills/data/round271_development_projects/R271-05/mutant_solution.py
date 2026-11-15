def drain(tasks, persist, acknowledge):
    results = []
    completed_ids = []
    for task in tasks:
        results.append(persist(task))
        completed_ids.append(task['id'])
    for task_id in completed_ids:
        acknowledge(task_id)
    return results
