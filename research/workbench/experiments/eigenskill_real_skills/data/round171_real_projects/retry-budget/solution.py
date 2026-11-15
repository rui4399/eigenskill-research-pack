def retry(operation, max_attempts):
    for i in range(max_attempts + 1):
        try:
            return operation()
        except RuntimeError:
            if i == max_attempts:
                raise
