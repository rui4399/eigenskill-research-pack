import re


def unique_slugs(names):
    used = set()
    result = []
    for name in names:
        base = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-') or 'item'
        candidate = base
        suffix = 2
        while candidate in used:
            candidate = f'{base}-{suffix}'
            suffix += 1
        used.add(candidate)
        result.append(candidate)
    return result
