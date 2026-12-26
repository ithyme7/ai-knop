"""User choices must preserve literal bounds, ordering and task isolation."""
from pathlib import Path
import sys
import unittest

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / ('termux' if (root / 'termux').is_dir() else '.local/share/ai')))
from live_limits import Limits
from live_supervisor import Task
from live_progress import Progress


def request(goal, **extra):
    return dict(doel=goal, modus='Bedienen', gekozen_apps=['Noord', 'Zuid'],
                actief='Noord', beurt=1, beeld=False, vorige_stap='', opties=[], **extra)


class Preferences(unittest.TestCase):
    def test_explicit_bounds_persist_through_unrelated_clarifications(self):
        r = request('Vergelijk Noord en Zuid. Gebruik minimaal de gekozen speling en maximaal de gekozen afstand.')
        task = Task(r)
        progress = Progress(r)
        task.observe(r, progress)
        self.assertFalse(task.clarify('14 min'))  # not a requested clarification
        self.assertFalse(task.limits.hints())
        task.pending = 'Wil je vijf of veertien minuten speling?'
        self.assertTrue(task.clarify('de tweede'))
        self.assertEqual(task.limits.hints(), ['speling >= 14 minuten'])
        task.pending = 'Welke afstand in km wil je: drie of acht km?'
        self.assertTrue(task.clarify('8 km'))
        previous = task.describe(r)
        self.assertEqual(previous['harde_eisen'], ['speling >= 14 minuten', 'afstand <= 8 km'])
        self.assertEqual(previous['antwoord_op_vraag']['antwoord'], '8 km')
        self.assertEqual(previous['eerdere_keuzes'][0]['antwoord'], 'de tweede')
        self.assertTrue(task.limits.conflict('Speling: 13,99 minuten. Afstand: 8 km.'))
        self.assertFalse(task.limits.conflict('Speling: 840 seconden. Afstand: 8000 meter.'))
        self.assertTrue(task.limits.conflict('Speling: 14 minuten. Afstand: 8,01 km.'))
        task.pending = 'Welke bron wil je eerst zien?'
        self.assertTrue(task.clarify('Zuid'))
        self.assertEqual(task.describe(r)['harde_eisen'], previous['harde_eisen'])
        self.assertEqual([c['antwoord'] for c in task.choices], ['de tweede', '8 km', 'Zuid'])
        task.pending = 'Wil je toch vijf minuten speling?'
        self.assertFalse(task.clarify('ja'))
        self.assertEqual(task.describe(r)['harde_eisen'], previous['harde_eisen'])

    def test_new_task_does_not_inherit_the_previous_users_choice(self):
        r = request('Gebruik minstens de gekozen speling.')
        old = Task(r)
        old.pending = 'Wil je vijf of veertien minuten speling?'
        self.assertTrue(old.clarify('14 minuten'))
        self.assertEqual(old.limits.hints(), ['speling >= 14 minuten'])
        new = Task(r)
        self.assertEqual(new.choices, [])
        self.assertEqual(new.limits.hints(), [])
        self.assertFalse(new.clarify('5 min'))

    def test_ambiguous_units_do_not_create_bounds(self):
        for question, answer in [('Kies vijf of veertien minuten speling?', '5 of 14 min'),
                                 ('Wil je een speling in minuten of uren?', '8'),
                                 ('Wil je vijf of veertien minuten speling?', '8 uur en 7 min'),
                                 ('Wil je vijf kilometer afstand?', '8 km')]:
            with self.subTest(question=question, answer=answer):
                limits = Limits('Gebruik minstens de gekozen speling.')
                limits.clarify(question, answer)
                self.assertEqual(limits.hints(), [])
                self.assertIn('speling', limits.unresolved)

    def test_pending_question_survives_rejected_private_answer(self):
        task = Task(request('Gebruik minstens de gekozen speling.'))
        task.pending = 'Wil je vijf of veertien minuten speling?'
        prior = task.pending
        for candidate in ('https://voorbeeld.nl/14', 'a@b.nl', '123456'):
            self.assertFalse(task.clarify(candidate))
            self.assertEqual(task.pending, prior)
            self.assertEqual(task.answers, 0)
        self.assertTrue(task.clarify('14 min'))
        self.assertEqual(task.limits.hints(), ['speling >= 14 minuten'])

    def test_one_quantity_cannot_answer_two_independent_metrics(self):
        limits = Limits('Gebruik minimaal de gekozen hoogte en maximaal de gekozen afstand.')
        self.assertEqual(set(limits.unresolved), {'hoogte', 'afstand'})
        limits.clarify('Welke hoogte en afstand wil je?', '8 cm')
        # Two independent hard requirements cannot be inferred from one
        # bare value unless the user/model question actually identifies one.
        self.assertEqual(limits.hints(), [])
        self.assertEqual(set(limits.unresolved), {'hoogte', 'afstand'})


if __name__ == '__main__':
    unittest.main()
