"""Read-only, local device facts. A missing Android permission is not a guess."""
from pathlib import Path
import math
import shutil
import time

BATTERY = {'hoe vol is mijn batterij', 'hoeveel batterij heb ik nog', 'wat is mijn batterijniveau',
           'hoeveel procent batterij heb ik', 'hoeveel procent batterij heb ik nog',
           'wat is het batterijpercentage', 'hoeveel batterij heb ik', 'batterijstatus'}
STORAGE = {'hoeveel opslag heb ik nog', 'hoeveel vrije ruimte heb ik', 'hoeveel opslag is er vrij',
           'hoeveel ruimte heb ik nog', 'hoeveel vrije opslag heb ik', 'opslagstatus'}
UPTIME = {'hoe lang staat mijn telefoon aan', 'hoe lang staat mijn toestel aan',
          'hoelang staat mijn telefoon aan', 'hoe lang draait het systeem', 'systeem uptime'}
STATUS = {'wat is mijn toestelstatus', 'hoe staat mijn telefoon ervoor', 'toestelstatus'}


def battery():
    # Android devices expose this only if the kernel and sandbox permit it.
    # Do not retry with root, shell, a network service or a new permission.
    try:
        with Path('/sys/class/power_supply/battery/capacity').open(encoding='ascii') as f:
            raw = f.read(16).strip()
        if not raw.isascii() or not raw.isdecimal():
            return None
        level = int(raw)
        return level if 0 <= level <= 100 else None
    except (OSError, UnicodeError):
        return None


def storage():
    try:
        # This is the filesystem containing Termux's private home, not all
        # storage volumes or a sum of the user's documents.
        usage = shutil.disk_usage(Path.home())
        if not 0 <= usage.free <= usage.total or usage.total <= 0:
            return None
        return usage.free, usage.total
    except OSError:
        return None


def uptime():
    try:
        # CLOCK_BOOTTIME includes suspend. A monotonic process clock does not.
        seconds = time.clock_gettime(time.CLOCK_BOOTTIME)
        return int(seconds) if math.isfinite(seconds) and seconds >= 0 else None
    except (OSError, ValueError, AttributeError, OverflowError):
        return None


def battery_text():
    value = battery()
    if value is None:
        return 'Batterijpercentage is niet lokaal beschikbaar voor Termux.'
    return f'De batterij staat op {value}%.'


def storage_text():
    value = storage()
    if value is None:
        return 'Vrije ruimte van de Termux-opslag is niet beschikbaar.'
    free, total = value
    def gb(n):
        return f'{n / 10**9:.1f}'.replace('.', ',')
    return f'Termux-opslag: {gb(free)} GB vrij van {gb(total)} GB op dit bestandssysteem.'


def uptime_text():
    value = uptime()
    if value is None:
        return 'Systeem-uptime is niet lokaal beschikbaar.'
    days, remaining = divmod(value, 86400)
    hours, seconds = divmod(remaining, 3600)
    day = 'dag' if days == 1 else 'dagen'
    minute = 'minuut' if seconds // 60 == 1 else 'minuten'
    return f'Het systeem draait {days} {day}, {hours} uur en {seconds // 60} {minute} sinds opstarten.'


def answer(q):
    if q in BATTERY:
        return battery_text()
    if q in STORAGE:
        return storage_text()
    if q in UPTIME:
        return uptime_text()
    if q in STATUS:
        return ' '.join((battery_text(), storage_text(), uptime_text()))
    return None
