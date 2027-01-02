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
