import re


def unique_slugs(names):
    return [re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-') or 'item' for name in names]
