"""Evidence ledger checks with wrong app, stale observations and hostile model output."""
from pathlib import Path
import sys
import unittest

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / ('termux' if (root / 'termux').is_dir() else '.local/share/ai')))
from live_objectives import Objectives, Incomplete
from live_progress import FIELD, PROOF, STALE, Progress, receipt


def screen(n=1, app='Noord', previous='', vision=False, seen=('Week',), loading=False, choices=()):
    row = dict(doel='Vergelijk de resultaten van Noord en Zuid.', modus='Bedienen',
               gekozen_apps=['Noord', 'Zuid'], actief=app, beurt=n, beeld=vision,
               vorige_stap=previous, zichtbaar=list(seen),
               opties=[dict(index=i + 1, type=kind, label=label)
                       for i, (kind, label) in enumerate(choices)])
    if loading:
        row['bezig_met_laden'] = True
    return row


def objective(app='Noord', kind='lezen', label='Lees de periode'):
    return dict(resultaat=label, app=app, soort=kind)


def ledger():
    goals = Objectives()
    goals.typed = True
    return goals


class Evidence(unittest.TestCase):
    def test_only_appropriate_app_and_loaded_screen_are_proof(self):
        goals = ledger()
        for n, app, loading in ((1, 'Noord', False), (2, 'Zuid', True), (3, 'Zuid', False)):
            goals.observe(screen(n, app, loading=loading))
        self.assertTrue(goals.supports(objective(), 1))
        self.assertFalse(goals.supports(objective(), 3))
        self.assertFalse(goals.supports(objective('Zuid'), 2))
        self.assertFalse(goals.supports(objective(), 99))
        self.assertFalse(goals.supports(objective(kind='invoeren'), 1))
        with self.assertRaises(Incomplete):
            goals.accept(screen(3, 'Zuid'), dict(action='done', doelen=[objective(), objective('Zuid')],
                                                 eindplek='Noord', bewijs=[1, 3]))

    def test_stale_and_replaced_visual_observations_cannot_be_referenced(self):
        goals = ledger()
        goals.observe(screen(1, vision=True))
        goals.observe(screen(2, 'Zuid'))
        goals.items = [objective(), objective('Zuid')]
        goals.proofs = [1, 2]
        goals.forget_images()
        self.assertEqual(goals.proofs, [0, 2])
        self.assertFalse(goals.supports(goals.items[0], 1))
        goals.observe(screen(3, 'Zuid', previous=STALE))
        self.assertEqual(goals.proofs, [0, 0])
        self.assertFalse(goals.supports(goals.items[1], 2))

    def test_pinned_cross_app_evidence_survives_long_detour_without_growth(self):
        goals = ledger()
        goals.items = [objective(), objective('Zuid')]
        goals.observe(screen())
        goals.proofs = [1, 0]
        for n in range(2, 140):
            goals.observe(screen(n, 'Zuid'))
            self.assertIn(1, goals.facts)
            self.assertIn(n, goals.facts)
            self.assertLessEqual(len(goals.facts), 32)
        self.assertTrue(goals.supports(goals.items[0], 1))
        self.assertFalse(goals.supports(goals.items[1], 2))
        with self.assertRaises(Incomplete):
            goals.accept(screen(140, 'Zuid'), dict(action='done', bewijs=[1, 2]))

    def test_rejected_receipt_cannot_establish_search_result(self):
        goals = ledger()
        r = screen(choices=[('search', 'Zoeken in deze app')], seen=())
        p = Progress(r)
        p.observe(r)
        goals.observe(r)
        goals.receipt(r, p)
        p.remember(r, dict(action='choose', index=1, value='resultaten'))
        first = receipt('search', 'Zoeken in deze app', 'resultaten', 'Noord')
        r = screen(2, previous=first + ' ' + FIELD, seen=())
        p.observe(r)
        goals.observe(r)
        goals.receipt(r, p)
        self.assertFalse(goals.supports(objective(kind='zoeken'), 2))
        # Android can confirm a result on a fresh page following the search.
        r = screen(3, previous='Wacht op de app', seen=('Zoekresultaten',))
        p.observe(r)
        goals.observe(r)
        goals.receipt(r, p)
        self.assertTrue(goals.supports(objective(kind='zoeken'), 3))
        # A previous receipt from Noord must not turn a switch to Zuid into a
        # completed search, even if the second app uses the same labels.
        r = screen(4, 'Zuid', previous=first + ' ' + PROOF[0], seen=('Zoekresultaten',))
        p.observe(r)
        goals.observe(r)
        goals.receipt(r, p)
        self.assertFalse(goals.supports(objective('Zuid', kind='zoeken'), 4))

    def test_search_in_one_app_cannot_refresh_an_older_result_in_another(self):
        goals = ledger()
        query = 'resultaten'
        first = receipt('search', '', query, 'Noord') + ' ' + PROOF[0]
        other = receipt('search', '', query, 'Zuid') + ' ' + PROOF[0]
        p = Progress(screen(previous=first))
        for tick, last in enumerate((first, other), 1):
            r = screen(tick, previous=last, seen=('Zoekresultaten',))
            p.observe(r)
            goals.observe(r)
            goals.receipt(r, p)
        self.assertTrue(goals.supports(objective(kind='zoeken'), 1))
        self.assertFalse(goals.supports(objective(kind='zoeken'), 2))

    def test_long_query_requires_exact_pending_receipt(self):
        goals = ledger()
        query = 'A' * 88
        start = screen(choices=[('search', 'Zoeken in deze app')])
        start['doel'] = 'Zoek ' + query
        p = Progress(start)
        p.observe(start)
        p.remember(start, dict(action='choose', index=1, value=query))
        last = receipt('search', '', query, 'Noord')[:79] + '… ' + PROOF[0]
        r = screen(2, previous=last, seen=('Zoekresultaten',))
        r['doel'] = start['doel']
        p.observe(r)
        self.assertTrue(p.confirmed)
        goals.observe(r)
        goals.receipt(r, p)
        self.assertTrue(goals.supports(objective(kind='zoeken'), 2))
        self.assertEqual(goals.facts[2]['zoekterm'], query)

    def test_malformed_first_reply_does_not_lock_model_generated_objectives(self):
        goals = ledger()
        r = screen(choices=[('nav', 'Menu')])
        goals.observe(r)
        bad = dict(action='choose', index=1, doelen=[objective(label='Verkeerde checklist')],
                   eindplek='', bewijs=[True])
        with self.assertRaises(Incomplete):
            goals.accept(r, bad)
        # bool is not an observation id. The malformed response must not
        # commit the plan; a correct replacement must be allowed to plan.
        self.assertEqual(goals.items, [])
        self.assertEqual(goals.proofs, [])
        corrected = dict(action='choose', index=1, doelen=[objective(label='Lees de juiste periode')],
                         eindplek='', bewijs=[0])
        self.assertEqual(goals.accept(r, corrected)['action'], 'choose')
        self.assertEqual(goals.items, [objective(label='Lees de juiste periode')])


if __name__ == '__main__':
    unittest.main()
