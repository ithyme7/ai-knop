"""Explicit, named, private assistant memory. Never part of model history.

There is no background collection and no natural-language inference of what
should be stored. Keys are labels, not paths. All readers and writers use the
same private lock and checked, atomically replaced JSON snapshot.
"""
from contextlib import contextmanager
from pathlib import Path
import fcntl
import json
import os
import re
import stat
import tempfile

MAX_ITEMS = 64
MAX_VALUE = 700
MAX_FILE = 256 * 1024
PAGE = 12
HELP = ('Lokaal geheugen: zeg "onthoud naam: waarde", "geheugen lees naam", '
        '"geheugen lijst" of "geheugen wis naam". Dit wordt niet automatisch met Codex gedeeld.')


def key(text):
    text = ' '.join(text.strip().casefold().split())
    if not 1 <= len(text) <= 40 or not any(c.isalnum() for c in text):
        return None
    return text if all(c.isalnum() or c in ' _-' for c in text) else None


def value(text):
    # Reject controls rather than silently deleting or rewriting user data.
    return isinstance(text, str) and 1 <= len(text) <= MAX_VALUE and bool(text.strip()) and all(c.isprintable() for c in text)


def parse(text):
    if not isinstance(text, str):
        return None
    text = re.sub(r'(?i)^jarvis(?:[,!:] *| +)(?=\S)', '', text.strip())
    if not re.match(r'(?i)^(?:geheugen|onthoud)(?:\s|$)', text):
        if text.casefold() in ('wat heb je onthouden?', 'wat heb je onthouden'):
            return ('list', 1)
        return None
    # Explicit memory requests never fall through to a model even if malformed.
    if len(text) > MAX_VALUE + 80 or not all(c.isprintable() for c in text):
        return ('help',)
    if re.fullmatch(r'(?i)geheugen(?: help)?', text):
        return ('help',)
    match = re.fullmatch(r'(?i)(?:geheugen onthoud|onthoud) ([^:]+):\s*(.+)', text)
    if match:
        name, body = key(match[1]), match[2].strip()
        if name is not None and value(body):
            return ('put', name, body)
    match = re.fullmatch(r'(?i)geheugen (lees|wis) (.+?)\??', text)
    if match:
        name = key(match[2])
        if name is not None:
            return ('get' if match[1].casefold() == 'lees' else 'delete', name)
    match = re.fullmatch(r'(?i)geheugen lijst(?: ([1-6]))?\??', text)
    if match:
        return ('list', int(match[1] or 1))
    return ('help',)


class InvalidMemory(ValueError):
    pass


def private_fd(fd):
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise InvalidMemory()


@contextmanager
def locked(folder):
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(folder / '.jarvis-memory.lock',
                 os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    try:
        private_fd(fd)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)


def read(folder):
    try:
        fd = os.open(folder / 'jarvis-memory.json', os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return {}
    with os.fdopen(fd, 'rb') as f:
        private_fd(f.fileno())
        data = f.read(MAX_FILE + 1)
    if len(data) > MAX_FILE:
        raise InvalidMemory()
    def unique(pairs):
        result = {}
        for k, v in pairs:
            if k in result:
                raise InvalidMemory()
            result[k] = v
        return result
    facts = json.loads(data, object_pairs_hook=unique)
    if not isinstance(facts, dict) or len(facts) > MAX_ITEMS or any(
            key(k) != k or not value(v) for k, v in facts.items()):
        raise InvalidMemory()
    return facts


def write(folder, facts, cancel):
    data = json.dumps(facts, ensure_ascii=False, sort_keys=True).encode('utf-8')
    if len(data) > MAX_FILE:
        raise InvalidMemory()
    fd, path = tempfile.mkstemp(prefix='.jarvis-memory-', dir=folder)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        if cancel():
            return False
        os.replace(path, folder / 'jarvis-memory.json')
        return True
    finally:
        Path(path).unlink(missing_ok=True)


def answer(request, cancel=lambda: False, *, folder=None):
    if cancel():
        return None
    if request == ('help',):
        return HELP
    folder = Path(folder) if folder is not None else Path.home() / '.local/share/ai'
    try:
        with locked(folder):
            if cancel():
                return None
            facts = read(folder)
            action = request[0]
            if action == 'list':
                names = sorted(facts)
                if not names:
                    return 'Je lokale geheugen is leeg.'
                page = request[1]
                pages = (len(names) + PAGE - 1) // PAGE
                if page > pages:
                    return f'Er zijn maar {pages} pagina’s met opgeslagen namen.'
                return (f'Lokaal geheugen ({len(names)} opgeslagen, pagina {page}/{pages}): '
                        + ', '.join(names[(page-1)*PAGE:page*PAGE]) + '.')
            name = request[1]
            if action == 'get':
                return f'{name}: {facts[name]}' if name in facts else 'Geen opgeslagen herinnering met die naam.'
            if action == 'delete':
                if name not in facts:
                    return 'Geen opgeslagen herinnering met die naam.'
                del facts[name]
                return f'"{name}" is uit het lokale geheugen gewist.' if write(folder, facts, cancel) else None
            if action == 'put':
                if name not in facts and len(facts) >= MAX_ITEMS:
                    return 'Je geheugen is vol. Wis eerst een opgeslagen naam.'
                existed = name in facts
                facts[name] = request[2]
                if not write(folder, facts, cancel):
                    return None
                return f'"{name}" is lokaal {"bijgewerkt" if existed else "bewaard"}; niet gedeeld met Codex.'
            return HELP
    except BlockingIOError:
        return 'Lokaal geheugen is even bezig. Probeer opnieuw.'
    except (OSError, ValueError, UnicodeError, RecursionError):
        return 'Lokaal geheugen is niet beschikbaar. Er is niets overschreven.'
