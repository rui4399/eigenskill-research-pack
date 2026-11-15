def combined_mean(batches):
    return sum(m for n,m in batches)/len(batches) if batches else None
