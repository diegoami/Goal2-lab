import json
from pathlib import Path
import unittest

from check_watched import RECORDS, compare


def fixture(backend, repeat, *, pace='watched', status='completed', score=None):
    return dict(pace=pace, assignment='A', arm='edit', input='same-save', backend=backend, repeat=repeat, status=status,
                result=dict(dict.fromkeys(RECORDS), playedScore=score))


class Watched(unittest.TestCase):
    def test_counts_failed_runs_and_separates_clock_modes(self):
        trials = [fixture('pypy', 1), fixture('pypy', 2), fixture('rust', 1, score=[1, 0]),
                  fixture('rust', 2, status='timeout'), fixture('pypy', 1, pace='quick')]
        summary = compare([dict(schema='goal2/watched-parity/1', trials=trials)])
        quick, watched = summary['cases']
        self.assertEqual((quick['pace'], quick['pairs']), ('quick', []))
        self.assertEqual((watched['enrolled'], watched['completed']), (4, 3))
        self.assertEqual(watched['pairs'], [dict(backend='rust', different=['playedScore'])])
        self.assertEqual(watched['repeats'], [dict(backend='pypy', repeat=2, different=[])])
        self.assertEqual(summary['failures'][0]['status'], 'timeout')

    def test_rejects_mismatched_fixtures(self):
        runs = [fixture('pypy', 1), dict(fixture('rust', 1), input='other')]
        with self.assertRaisesRegex(ValueError, 'mismatched fixture'):
            compare([dict(schema='goal2/watched-parity/1', trials=runs)])

    def test_published_watched_and_quick_matrix(self):
        root = Path(__file__).resolve().parents[1] / 'evidence/issue-5'
        watched, quick = [json.loads((root / f'{mode}.json').read_bytes()) for mode in ('watched', 'quick')]
        expected = {(side, arm, backend, repeat) for side in ('A', 'B') for arm in ('hold', 'edit')
                    for backend in ('pypy', 'rust', 'python') for repeat in (1, 2)}
        self.assertEqual({(row['assignment'], row['arm'], row['backend'], row['repeat']) for row in watched['trials']}, expected)
        summary = compare([watched, quick])
        self.assertEqual(summary['failures'], [])
        self.assertEqual(len(summary['hold_edit']), 12)
        self.assertEqual(sum(row['enrolled'] for row in summary['cases']), 27)
        self.assertTrue(all(not check['different'] for row in summary['cases'] for check in row['pairs'] + row['repeats']))
        for row in watched['trials'] + quick['trials']:
            self.assertEqual((row['result']['fixture'], row['result']['managedSlot']), ([9, 1, 8, 20], int(row['assignment'] == 'A')))
            for entry in row['result']['trace']:
                self.assertLessEqual(set(entry), {'label', 'phase', 'decision', 'revision', 'minute', 'score', 'view', 'status', 'reason', 'effective'})
                self.assertRegex(entry['view'], r'^[a-f0-9]{64}$')
