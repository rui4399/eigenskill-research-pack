def retry_delay(attempt,base,cap,jitter):
    return min(cap,base*attempt+jitter)
