"""Adversarial recovery checks against synthetic menus; no app or model calls."""
from itertools import permutations
from pathlib import Path
import sys
import unittest

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / ('termux' if (root / 'termux').is_dir() else '.local/share/ai')))
from live_progress import Progress, NO_EFFECT, REJECTED, STALE, receipt
from live_route import OPENED
from live_supervisor import Task, status


def screen(n=1, app='Noord', choices=(), previous='', vision=False, seen=(), **kw):
    return dict(doel='Open Menu en zoek Kaart in Noord.', modus='Bedienen',
                gekozen_apps=['Noord', 'Zuid'], actief=app, beurt=n,
                beeld=vision, vorige_stap=previous, zichtbaar=list(seen),
                opties=[dict(index=i + 1, type=kind, label=label)
                        for i, (kind, label) in enumerate(choices)], **kw)


def remember(progress, request, label):
    index = next(row['index'] for row in request['opties'] if row['label'] == label)
    progress.remember(request, dict(action='choose', index=index, value=''))


class Recovery(unittest.TestCase):
    def test_failed_action_is_bound_to_menu_not_index(self):
        rows = [('nav', 'Menu'), ('nav', 'Kaart'), ('nav', 'Help')]
        for failure in (NO_EFFECT, REJECTED):
            for order in permutations(rows):
                with self.subTest(failure=failure, order=order):
                    request = screen(choices=rows)
                    progress = Progress(request)
                    progress.observe(request)
                    remember(progress, request, 'Menu')
                    request = screen(2, choices=order, previous=failure)
                    progress.observe(request)
                    blocked = next(r['index'] for r in request['opties'] if r['label'] == 'Menu')
                    self.assertEqual(progress.forbidden, {blocked})
                    self.assertFalse(progress.confirmed)
                    described = progress.describe(request)
                    self.assertEqual([r['label'] for r in described['opties'] if r['type'] == 'zonder_effect'], ['Menu'])
                    self.assertEqual(request['opties'][blocked - 1]['type'], 'nav')

    def test_failed_label_can_exist_in_another_app(self):
        rows = [('nav', 'Menu'), ('app', 'Zuid')]
        request = screen(choices=rows)
        progress = Progress(request)
        progress.observe(request)
        remember(progress, request, 'Menu')
        request = screen(2, choices=rows, previous=NO_EFFECT)
        progress.observe(request)
        remember(progress, request, 'Zuid')
        request = screen(3, 'Zuid', [('nav', 'Menu'), ('app', 'Noord')], OPENED)
        progress.observe(request)
        self.assertTrue(progress.confirmed)
        self.assertNotIn(1, progress.forbidden)
        self.assertEqual(progress.trail[-1]['effect'], 'app nu actief')

    def test_stale_action_cannot_turn_into_success_on_later_screen(self):
        rows = [('nav', 'Menu'), ('nav', 'Kaart')]
        request = screen(choices=rows)
        progress = Progress(request)
        progress.observe(request)
        remember(progress, request, 'Menu')
        progress.observe(screen(2, choices=rows, previous=STALE))
        self.assertFalse(progress.confirmed)
        self.assertEqual(progress.trail, [])
        progress.observe(screen(3, choices=rows, previous=receipt('nav', 'Menu', '', 'Noord')))
        self.assertFalse(progress.confirmed)
        self.assertEqual(progress.trail, [])

    def test_same_pixels_order_independent_blocks_no_progress(self):
        rows = [('nav', 'Menu'), ('nav', 'Kaart')]
        request = screen(choices=rows, vision=True)
        progress = Progress(request)
        progress.observe(request, [b'synthetic-frame'])
        remember(progress, request, 'Menu')
        progress.observe(screen(2, choices=rows[::-1], vision=True,
                                previous=receipt('nav', 'Menu', '', 'Noord')), [b'synthetic-frame'])
        self.assertTrue(progress.confirmed)
        self.assertEqual(progress.forbidden, {2})
        self.assertIn('onveranderd', progress.trail[-1]['effect'])
        # The same entry on a changed image can be a new valid action.
        progress.observe(screen(3, choices=rows, vision=True), [b'synthetic-frame-2'])
        self.assertNotIn(1, progress.forbidden)

    def test_history_bounded_without_false_cycles_for_unique_frames(self):
        rows = [('nav', 'Menu'), ('nav', 'Help')]
        request = screen(choices=rows, vision=True)
        progress = Progress(request)
        progress.observe(request, [b'initial'])
        for i in range(2, 160):
            remember(progress, request, 'Menu')
            request = screen(i, choices=rows, vision=True, previous=receipt('nav', 'Menu', '', 'Noord'))
            progress.observe(request, [i.to_bytes(2, 'big')])
            self.assertFalse(progress.forbidden)
            self.assertLessEqual(len(progress.trail), 32)
            self.assertLessEqual(len(progress.visual_hops), 32)
            self.assertLessEqual(len(progress.describe(request)['uitgevoerd']), 12)


class RecoveryBudget(unittest.TestCase):
    def test_repeated_choice_does_not_open_another_prompt(self):
        request = screen()
        progress = Progress(request)
        task = Task(request)
        task.observe(request, progress)
        prompt = status('ask', 'Welke bron eerst?', 'keuze')
        self.assertEqual(task.assess(request, prompt, progress, '', None)['reason'], 'keuze')
        self.assertTrue(task.clarify('Noord'))
        for _ in range(2):
            self.assertEqual(task.assess(request, prompt, progress, '', None)['action'], 'wait')
            self.assertFalse(task.pending)
        self.assertEqual(task.assess(request, prompt, progress, '', None)['reason'], 'route')
        self.assertFalse(task.pending)
        self.assertEqual(task.answers, 1)
        self.assertEqual(task.describe(request)['antwoord_op_vraag']['antwoord'], 'Noord')

    def test_control_wait_is_not_an_unbounded_retry(self):
        request = screen(choices=[('nav', 'Menu')])
        progress = Progress(request)
        task = Task(request)
        results = []
        for n in range(1, 15):
            request = screen(n, choices=[('nav', 'Menu')], previous='Wacht op de app' if n > 1 else '')
            progress.observe(request)
            task.observe(request, progress)
            action = task.assess(request, status('wait', 'Nog controleren.', 'controle'),
                                 progress, 'controle', None)
            results.append(action)
            if action['action'] == 'ask':
                break
        self.assertLessEqual(len(results), 10)
        self.assertEqual(results[-1]['action'], 'ask')
        self.assertEqual(results[-1]['reason'], 'route')
        self.assertNotEqual(results[-1]['action'], 'done')

    def test_exhausted_clarification_limit_does_not_open_fourth_pending_choice(self):
        request = screen()
        progress = Progress(request)
        task = Task(request)
        progress.observe(request)
        task.observe(request, progress)
        for i in range(3):
            choice = task.assess(request, status('ask', f'Keuze {i}?', 'keuze'), progress, '', None)
            self.assertEqual(choice['reason'], 'keuze')
            self.assertTrue(task.clarify('Ja'))
        last = task.assess(request, status('ask', 'Keuze 4?', 'keuze'), progress, '', None)
        self.assertEqual(last['action'], 'ask')
        self.assertNotEqual(last['reason'], 'keuze')
        self.assertFalse(task.pending)
        self.assertFalse(task.clarify('Ja'))

    def test_inspection_requires_current_available_capture(self):
        request = screen(vision=True)
        progress = Progress(request)
        task = Task(request)
        progress.observe(request, [b'synthetic image'])
        task.observe(request, progress)
        decision = task.assess(request, status('inspect', 'Ik wil het beeld zien.', ''), progress, '', None)
        self.assertNotEqual(decision['action'], 'inspect')
        # Conversely, an explicitly available, previously unseen image is
        # a meaningful recovery step and must not be discarded by the budget.
        available = screen(2, beeld_mogelijk=True)
        progress.observe(available)
        task.observe(available, progress)
        self.assertEqual(task.assess(available, status('inspect', 'Ik controleer het.', ''),
                                     progress, '', None)['action'], 'inspect')


if __name__ == '__main__':
    unittest.main()
