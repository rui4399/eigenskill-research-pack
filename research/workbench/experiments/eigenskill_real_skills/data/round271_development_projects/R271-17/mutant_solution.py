import re


def unique_slugs(names):
    counts = {}
    result = []
    for name in names:
        base = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-') or 'item'
        counts[base] = counts.get(base, 0) + 1
        result.append(base if counts[base] == 1 else f'{base}-{counts[base]}')
    return result
