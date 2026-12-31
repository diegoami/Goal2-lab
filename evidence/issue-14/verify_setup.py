"""Normalize the upstream retained setup experiment without copying game records."""

import argparse
import json
from pathlib import Path
import subprocess
import sys


ENGINE = 'eaac10d63776131f6307ecb2411002a59edd1fbc'


def arm(report):
    from test_headless_debug_765 import digest

    teams = report['live']['teams']
    setups = []
    for receipt in report['commands']:
        command = receipt['command']
        slot = command['slot']
        team = teams[slot]
        applied = command['setup'] or {}
        players = {p['player']: p for p in team['players']}
        setups.append(dict(
            slot=slot, team=team['team'], status=receipt['status'],
            intended=applied, effective_defence=team['defence_system'],
            effective_position=[[p, players[p]['position']] for p, _ in applied.get('positions', [])],
            effective_own=[[p, players[p]['own']] for p, _ in applied.get('own_tactics', [])],
            effective_marking=[[p, players[p]['marking']] for p, _ in applied.get('marking', [])],
            held_other_side_sha256=digest(receipt['before']['teams'][1 - slot]),
        ))
    return dict(prefix_sha256=report['prefix'], first_pitch_sha256=digest(report['pitch']),
                teams=[dict(team=t['team'], eleven=t['eleven'], posts_sha256=digest(t['posts']),
                            defence_system=t['defence_system']) for t in teams],
                accepted_managed_captains=report['captains'], setups=setups, native_changes=report['native_changes'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archaeology', type=Path)
    args = parser.parse_args()
    root = args.archaeology.resolve()
    head = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip()
    if head != ENGINE:
        parser.error(f'the setup proof requires archaeology {ENGINE}')
    if sys.implementation.name != 'pypy':
        parser.error('run the proof under PyPy 3.11')
    sys.path[0:0] = [str(root / 'tests'), str(root / 'runtime')]
    from test_headless_debug_765 import DATA_SHA256, DATE, TIME
    from test_headless_setup import experiment

    pairs = [dict(managed=row['managed'], controllers=row['controllers'],
                  hold=arm(row['hold']), treatment=arm(row['treatment'])) for row in experiment()]
    print(json.dumps(dict(mode='debug', engine=head, backend='python-port', fixture=[9, 1, 8, 20],
                          rules='original-friendly', data_sha256=DATA_SHA256, date=DATE, time=TIME,
                          stock_hold_parity_through_kickoff=True, pairs=pairs), indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
