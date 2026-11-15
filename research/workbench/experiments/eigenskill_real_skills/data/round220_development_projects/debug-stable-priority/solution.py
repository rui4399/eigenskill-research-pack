def schedule(jobs):
    return [label for priority,label in sorted(jobs,reverse=True)]
