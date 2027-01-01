"""Check the public Lab #4 receipts without the private fixture files."""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def load(name):
    return json.loads((ROOT / f'{name}.json').read_bytes())


def verify():
    native = load('native')
    profiles = {(case['profile'], case['kind']): case for case in native['budgets']}
    for key, budget in ((('original', 1), 5), (('original', 200), 2), (('owner', 1), 255), (('owner', 200), 5)):
        profile = profiles[key]
        assert profile['initial'] == budget
        assert [edit['after'] for edit in profile['exchanges']] == list(range(budget - 1, budget - 1 - (6 if budget == 255 else budget), -1))
        assert (profile['excess'] is None) == (budget == 255)
    assert {profile['managed'] for profile in profiles.values()} == {7, 19}
    stops = native['extra_time']['stops']
    assert [(stop['half'], stop['left']) for stop in stops] == [(1, 5), (2, 4)]
    for stop in stops:
        assert stop['native_admission'] and stop['refusal'].startswith('edit_only needs')
        assert any([event['off'], event['on']] == stop['pair'] and event['minute'] == stop['minute'] for event in native['extra_time']['exchanges'])
    registrations = load('profiles')
    assert [(row['capacity'], row['bench'], len(row['extras'])) for row in registrations] == [(20, 9, 0), (22, 9, 0), (22, 10, 1), (22, 11, 2)]
    assert len(registrations[0]['exchanges']) == 6
    for row in registrations:
        assert set(row['extras']) <= {edit['on'] for edit in row['exchanges']}
    browser = load('browser')
    assert browser['engine'] == 'rust' and browser['registered'] == 22
    assert browser['offerDecisions'][0] < browser['offerDecisions'][1]
    exchange = browser['exchange']
    assert exchange['incoming'] in browser['filled'] and exchange['remaining'] == exchange['prior'] - 1
    assert exchange['formation'][0] != exchange['formation'][1]
    assert exchange['outgoingWasCaptain']
    assert browser['publication'] == {'reloaded': True, 'staleWorker': 'expired', 'liveRoundRolledBack': True}
    competitive = browser['competitive']
    assert competitive['fixture'][1] != 1 and competitive['firstExcess'] == 'action_unavailable'
    assert [row['remaining'] for row in competitive['exchanges']] == [4, 3, 2, 1, 0]
    cases = {case['case']: case for case in load('debug-cases')}
    assert set(cases) == {'keeper', 'dismissal', 'extra-time'}
    assert all(case['result'] for case in cases.values())
    assert any(event['kind'] == 'sending_off' for event in cases['dismissal']['trace'])
    assert {stop['half'] for stop in cases['extra-time']['stops'] if stop['phase'] == 'extra_time'} == {1, 2}


if __name__ == '__main__':
    verify()
