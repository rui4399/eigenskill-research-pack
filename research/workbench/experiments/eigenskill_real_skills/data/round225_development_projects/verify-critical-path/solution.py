def meets_deadline(durations,deps,deadline):
    return sum(durations.values())<=deadline
