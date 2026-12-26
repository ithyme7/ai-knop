"""Independent per-app search obligations, stale evidence and reconnect races."""
from pathlib import Path
import sys
import unittest

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / ('termux' if (root / 'termux').is_dir() else '.local/share/ai')))
from live_supervisor import Task, status
from live_progress import Progress, PROOF, STALE, FIELD
from live_route import OPENED

GOAL = 'Zoek in beide apps Noord en Zuid naar Kaart en vergelijk de resultaten per app.'


def screen(n=1, app='Noord', previous='', seen=(), visual=False, options=()):
    return dict(doel=GOAL, modus='Bedienen', gekozen_apps=['Noord', 'Zuid'],
                actief=app, beurt=n, beeld=visual, vorige_stap=previous,
                zichtbaar=list(seen), opties=[dict(index=i+1, type=kind, label=label, **more)
                    for i, (kind, label, more) in enumerate(options)])


def search_receipt(app, conclusion=PROOF[0]):
    return f'Zoek ‘Kaart’ in {app} {conclusion}'


class CrossApp(unittest.TestCase):
    def setUp(self):
        start = screen()
        self.progress = Progress(start)
        self.task = Task(start)

    def observe(self, r):
        self.progress.observe(r, [b'synthetic image'] if r['beeld'] else [])
        self.task.observe(r, self.progress)

    def candidate_done(self, r):
        return self.task.assess(r, status('done', 'Beide zijn vergeleken.', ''), self.progress, '', None)

    def test_visit_without_search_does_not_finish_second_app(self):
        first = screen(1, previous=search_receipt('Noord'), seen=['Kaart'])
        self.observe(first)
        self.assertIn('Noord', self.task.lookup_by_app)
        second = screen(2, 'Zuid', previous=OPENED, seen=['Menu'])
        self.observe(second)
        self.assertEqual(self.task.open, [])  # both observed
        self.assertNotIn('Zuid', self.task.lookup_by_app)
        self.assertTrue(self.task.outstanding & 32)  # second search still missing
        self.assertNotEqual(self.candidate_done(second)['action'], 'done')
        third = screen(3, 'Zuid', previous=search_receipt('Zuid'), seen=['Kaart'])
        self.observe(third)
        self.assertEqual(set(self.task.lookup_by_app), {'Noord', 'Zuid'})
        self.assertFalse(self.task.outstanding)
        self.assertEqual(self.candidate_done(third)['action'], 'done')

    def test_stale_second_search_keeps_first_apps_proof(self):
        self.observe(screen(1, previous=search_receipt('Noord'), seen=['Kaart']))
        self.observe(screen(2, 'Zuid', previous=search_receipt('Zuid'), seen=['Kaart']))
        after = screen(3, 'Zuid', previous=STALE, seen=['Menu'])
        self.observe(after)
        self.assertEqual(self.task.lookup_by_app, {'Noord': 1})
        self.assertTrue(self.task.outstanding & 32)
        self.assertNotEqual(self.candidate_done(after)['action'], 'done')

    def test_reconnect_removes_visual_result_but_not_text_result(self):
        self.observe(screen(1, previous=search_receipt('Noord'), seen=['Kaart']))
        typed = screen(2, 'Zuid', previous=search_receipt('Zuid', FIELD),
                       visual=True, options=[('input', 'Leeg zoekveld', {})])
        self.observe(typed)
        self.assertNotIn('Zuid', self.task.lookup_by_app)
        self.observe(screen(3, 'Zuid', previous='Wacht op de app', visual=True,
                            options=[('review', 'Kaart', {'inhoud': True})]))
        self.assertIn('Zuid', self.task.visual_lookups)
        self.task.forget_images()
        self.assertEqual(self.task.lookup_by_app, {'Noord': 1})
        after = screen(4, 'Zuid', previous='Wacht op de app', seen=['Menu'])
        self.observe(after)
        self.assertTrue(self.task.outstanding & 32)
        self.assertNotEqual(self.candidate_done(after)['action'], 'done')

    def test_wrong_app_receipt_is_not_a_search_result(self):
        self.observe(screen(1, previous=search_receipt('Noord'), seen=['Kaart']))
        second = screen(2, 'Zuid', previous=search_receipt('Noord'), seen=['Menu'])
        self.observe(second)
        self.assertNotIn('Zuid', self.task.lookup_by_app)
        self.assertTrue(self.task.outstanding & 32)


if __name__ == '__main__':
    unittest.main()
