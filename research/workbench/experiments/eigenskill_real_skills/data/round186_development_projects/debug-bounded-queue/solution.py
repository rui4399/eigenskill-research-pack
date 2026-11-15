def enqueue(queue,item,capacity):
    queue.append(item)
    return len(queue)<=capacity
