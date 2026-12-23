"""Conservative comparison of common version numbers. Never evaluate project code."""
from datetime import date
from functools import lru_cache
import re

# Ignored labels are release / platform variants used by Maven artifacts.
_PATTERN = re.compile(
    r'v?(\d{1,12}(?:\.\d{1,12}){0,7})'
    r'(?:[._-]?(dev|snapshot|a|alpha|b|beta|m|milestone|rc|cr|pre|final|release|ga|sp|post|jre|android)'
    r'(?:[._-]?(\d{1,8}))?)?(?:\+[a-z0-9._-]+)?$', re.I)
_DATED = re.compile(r'v?([0-9]{1,12}(?:\.[0-9]{1,12}){2,7})\.v([0-9]{8})', re.I)
_RANK = {'dev': -6, 'snapshot': -5, 'a': -4, 'alpha': -4, 'b': -3, 'beta': -3,
         'm': -2, 'milestone': -2, 'rc': -1, 'cr': -1, 'pre': -1, 'sp': 1, 'post': 1}


@lru_cache(maxsize=16384)
def number(raw):
    if not raw or len(raw) >= 120:
        return None
    raw = raw.strip()
    m = _PATTERN.fullmatch(raw)
    if not m:
        dated = _DATED.fullmatch(raw)
        if not dated:
            return None
        try:
            date.fromisoformat(dated[2])
        except ValueError:
            return None
        # A Jetty-style build date orders releases only within the same base.
        return number(dated[1])[:-1] + (int(dated[2]),)
    parts = tuple(int(x) for x in m[1].split('.'))
    return parts + (0,) * (8 - len(parts)) + (_RANK.get((m[2] or '').lower(), 0), int(m[3] or 0))


def stable(raw):
    n = number(raw)
    return n is not None and n[-2] >= 0


def branch(raw):
    n = number(raw)
    return f"{n[0]}.{n[1]}" if n else ''


def key(ecosystem, name):
    if ecosystem == 'PyPI':
        name = re.sub('[-_.]+', '-', name.lower())
    elif ecosystem in ('npm', 'NuGet', 'Packagist'):
        name = name.lower()
    return f'{ecosystem}:{name}'


def _compare_bound(version, bound):
    v, b = number(version), number(bound)
    if v is None or b is None:
        return None
    if v[:-1] == b[:-1] and v[-2] == 0 and (v[-1] or b[-1]):
        dated = _DATED.fullmatch(version.strip())
        bound_dated = _DATED.fullmatch(bound.strip())
        # An undated boundary covers its release base. A dated boundary
        # requires the actual build date if the input has that same base.
        if bound_dated and not dated:
            return None
        if dated and not bound_dated:
            return 0 if not b[-1] else None
    return (v > b) - (v < b)


def matches(version, rule):
    """Return True, False or None (insufficient evidence). Intervals are [from,fix) or [from,through]."""
    if rule.get('exact'):
        return version in rule['exact']
    lo = _compare_bound(version, rule.get('from', '0'))
    if lo is None:
        return None
    if lo < 0:
        return False
    for field in ('fix', 'through', 'before'):
        if field in rule:
            hi = _compare_bound(version, rule[field])
            if hi is None:
                return None
            return hi <= 0 if field == 'through' else hi < 0
    return True


def cvss3(vector):
    """FIRST CVSS v3.0/3.1 base score (round up to the next tenth)."""
    if not vector or not vector.startswith(('CVSS:3.1/', 'CVSS:3.0/')):
        return None
    try:
        x = dict(m.split(':', 1) for m in vector.split('/')[1:])
        changed = {'C': True, 'U': False}[x['S']]
        impact = {'H': .56, 'L': .22, 'N': 0}
        iss = 1 - (1-impact[x['C']]) * (1-impact[x['I']]) * (1-impact[x['A']])
        base = 7.52*(iss-.029) - 3.25*(iss-.02)**15 if changed else 6.42*iss
        if base <= 0:
            return 0.0
        av = {'N': .85, 'A': .62, 'L': .55, 'P': .2}[x['AV']]
        ac = {'L': .77, 'H': .44}[x['AC']]
        pr = {'N': .85, 'L': .68 if changed else .62, 'H': .50 if changed else .27}[x['PR']]
        ui = {'N': .85, 'R': .62}[x['UI']]
        score = min((base+8.22*av*ac*pr*ui)*(1.08 if changed else 1), 10)
        return (round(score*100000)+9999)//10000 / 10
    except (KeyError, ValueError):
        return None
