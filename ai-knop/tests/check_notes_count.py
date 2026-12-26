"""Word-count parsing is local and does not need Android or a model."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / '.local/share/ai'))
from note_writer import LiveError, requested

for text, expected in [('20k woorden', 20000), ('20.000 woorden', 20000),
                       ('00020 woorden', 20), ('een korte notitie', 0)]:
    assert requested(text) == expected, text
for text in ('0 woorden', '20001 woorden', '21k woorden', '9' * 10000 + ' woorden'):
    try:
        requested(text)
    except LiveError:
        pass
    else:
        raise AssertionError(text[:30])
print('Word counts and oversized input OK')
