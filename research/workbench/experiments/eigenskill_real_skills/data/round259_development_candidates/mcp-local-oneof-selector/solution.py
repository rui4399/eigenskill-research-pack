def selector_ok(args):
    return any(isinstance(args.get(k),str) and len(args[k])>0 for k in ("path","uri"))
