"""Gurman source grouping; no matching by guessed location or network requests."""
from collections import Counter, defaultdict
from ortak import C
import re

def key(value):
    return re.sub(r'[^a-z0-9]', '', C.fold(value))

ALIASES = {
    'buyukcekmeceistanbul': ('istanbul', 'Büyükçekmece'),
    'muratpasaantalya': ('antalya', 'Muratpaşa'),
    'urlaizmir': ('izmir', 'Urla'),
    'afyon': ('afyonkarahisar', None),
}
def province(value, allowed):
    k = key(value)
    target = ALIASES.get(k, (k, None))[0]
    return target if target in allowed else None

def publication_rows(raw, allowed):
    """Keep existing source links; new alias rows carry no Google metadata."""
    groups = defaultdict(list)
    for k, rows in raw.items():
        target = province(k, allowed)
        if target is None:
            continue
        for row in rows:
            r = list(row[:8])
            r += [None] * (8-len(r))
            if k in ALIASES:
                r[1] = r[1] or ALIASES[k][1] or ''
                r[3:8] = [None, None, '', None, 0]
                r.append('kaynak')
            groups[target].append(r)
    counts = Counter(r[5] for rows in groups.values() for r in rows if r[5])
    for rows in groups.values():
        for r in rows:
            if r[5] and counts[r[5]]>1:
                r[5:8] = ['', None, 0]
                r.append('inceleme')
    return groups
