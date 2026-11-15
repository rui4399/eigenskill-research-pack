def cancel(pending,request_id):
    return ([item for item in pending if str(item[0])!=str(request_id)], [p for i,p in pending if str(i)==str(request_id)])
