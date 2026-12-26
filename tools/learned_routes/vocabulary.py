"""Stable storage codes. Append only; a change in meaning requires a schema bump."""
from enum import IntEnum


class Nav(IntEnum):
    MENU = 1
    MORE_OPTIONS = 2
    OVERVIEW = 3
    LIBRARY = 4
    COLLECTIONS = 5
    DISCOVER = 6
    EXPLORE = 7
    HELP = 8
    INFORMATION = 9
    INFO = 10
    EN_OVERVIEW = 11
    EN_EXPLORE = 12
    EN_LIBRARY = 13
    VIEW_ALL = 14
    MORE = 15
    MAP = 16


LABELS = dict(zip(Nav, ('Menu', 'Meer opties', 'Overzicht', 'Bibliotheek',
    'Collecties', 'Ontdekken', 'Verkennen', 'Help', 'Informatie', 'Info',
    'Overview', 'Explore', 'Library', 'Bekijk alles', 'Meer', 'Kaart')))
BY_LABEL = {label: code for code, label in LABELS.items()}
MAX_MASK = (1 << len(Nav)) - 1


def mask(codes):
    result = 0
    for code in codes:
        if type(code) is not Nav:
            return 0
        bit = 1 << (code.value - 1)
        if result & bit:
            return 0
        result |= bit
    return result if result.bit_count() >= 2 else 0


def valid_mask(value):
    return type(value) is int and 0 < value <= MAX_MASK and value.bit_count() >= 2


def includes(value, code):
    return type(code) is Nav and bool(value & (1 << (code.value - 1)))
