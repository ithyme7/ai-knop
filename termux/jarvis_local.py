"""Small, deterministic answers. No model, network, shell or phone actions.

Only complete, unambiguous questions are recognized. Returning None hands the
original request back to the normal planner, including every constraint.
"""
from datetime import datetime, timedelta
import re
import jarvis_math
import jarvis_device

DAYS = ('maandag', 'dinsdag', 'woensdag', 'donderdag', 'vrijdag', 'zaterdag', 'zondag')
MONTHS = ('januari', 'februari', 'maart', 'april', 'mei', 'juni', 'juli', 'augustus',
          'september', 'oktober', 'november', 'december')
CLOCK = {'hoe laat is het', 'wat is de tijd', 'wat is de huidige tijd', 'hoe laat is het nu'}
DATE = {'welke datum is het', 'wat is de datum', 'wat is de datum vandaag',
        'welke dag is het', 'welke dag is het vandaag', 'welke dag hebben we vandaag'}
TOMORROW = {'welke datum is het morgen', 'welke dag is het morgen', 'welke dag is morgen'}
YESTERDAY = {'welke datum was het gisteren', 'welke dag was het gisteren'}
GREETING = {'hoi', 'hallo', 'hey', 'goedemorgen', 'goedemiddag', 'goedenavond', 'jarvis'}


def normalized(question):
    # This limit only selects an optimization, not an input limit.
    if not isinstance(question, str) or not 1 <= len(question) <= 256:
        return None
    if any(not c.isprintable() for c in question):
        return None
    s = ' '.join(question.strip().lower().split())
    s = re.sub(r'^jarvis(?:[,!:] *| +)(?=\S)', '', s)
    return s.rstrip('?!.')


def answer(question, *, clock=None):
    """Return a short fact or None. Read the current clock for every question."""
    q = normalized(question)
    if q is None:
        return None
    if q in GREETING:
        return 'Ik ben er. Wat kan ik voor je doen?'
    if q not in CLOCK | DATE | TOMORROW | YESTERDAY:
        return jarvis_device.answer(q) or jarvis_math.answer(q)
    now = (clock or (lambda: datetime.now().astimezone()))()
    if q in CLOCK:
        return 'Het is ' + now.strftime('%H:%M') + ' volgens de lokale klok.'
    if q in TOMORROW:
        now += timedelta(days=1)
        prefix = 'Morgen is'
    elif q in YESTERDAY:
        now -= timedelta(days=1)
        prefix = 'Gisteren was'
    else:
        prefix = 'Vandaag is'
    return f'{prefix} {DAYS[now.weekday()]} {now.day} {MONTHS[now.month - 1]} {now.year}.'


def main(argv=None):
    import sys
    import jarvis_memory

    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv == ['--help']:
        print('Jarvis lokaal: tijd, datum, rekenen, toestelstatus en expliciet geheugen.')
        print('Voorbeeld: ai jarvis hoe laat is het?')
        print('Voorbeeld: ai jarvis bereken "(2 + 3) * 4"')
        print('Voorbeeld: ai jarvis onthoud project: nieuwe app')
        print('Andere doelen: gebruik ai v of de AI-knop.')
        return 0
    question = ' '.join(argv)
    memory = jarvis_memory.parse(question)
    result = jarvis_memory.answer(memory) if memory is not None else answer(question)
    if result is None:
        print('Geen lokale actie of feit herkend. Gebruik ai v voor andere opdrachten.', file=sys.stderr)
        return 2
    print(result)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
