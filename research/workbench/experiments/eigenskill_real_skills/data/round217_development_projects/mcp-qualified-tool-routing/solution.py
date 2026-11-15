def resolve(catalog,server,name):
    return next(((s,name) for s,tools in catalog.items() if name in tools),None)
