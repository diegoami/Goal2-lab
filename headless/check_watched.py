"""Summarize deterministic repetitions and browser/headless parity from watched receipts."""

import argparse
from collections import defaultdict
import json
from pathlib import Path


RECORDS = ('fixture', 'managedSlot', 'trace', 'samples', 'keyFrames', 'eventCount', 'events', 'playedScore', 'result', 'publication', 'reload')


def differences(left, right):
    return [key for key in RECORDS if left.get(key) != right.get(key)]


def compare(receipts):
    cases = defaultdict(dict)
    failures = []
    for receipt in receipts:
        if receipt.get('schema') != 'goal2/watched-parity/1':
            raise ValueError('unsupported watched receipt')
        for trial in receipt['trials']:
            context = (trial['pace'], trial['assignment'], trial['arm'])
            key = trial['backend'], trial['repeat']
            if key in cases[context]:
                raise ValueError(f'duplicate trial {context}/{key}')
            cases[context][key] = trial
            if trial['status'] != 'completed':
                failures.append(dict(pace=context[0], assignment=context[1], arm=context[2], backend=key[0], repeat=key[1], status=trial['status']))
    report = []
    for (pace, assignment, arm), trials in sorted(cases.items()):
        completed = {key: run for key, run in trials.items() if run['status'] == 'completed'}
        if len({run['input'] for run in trials.values()}) != 1:
            raise ValueError(f'mismatched fixture inputs for {pace}/{assignment}/{arm}')
        if any(set(run['result']) != set(RECORDS) for run in completed.values()):
            raise ValueError('incomplete successful trial')
        repeats, pairs = [], []
        for (engine, number), run in sorted(completed.items()):
            if number != 1 and (engine, 1) in completed:
                repeats.append(dict(backend=engine, repeat=number, different=differences(completed[engine, 1]['result'], run['result'])))
            if number == 1 and engine != 'pypy' and ('pypy', 1) in completed:
                pairs.append(dict(backend=engine, different=differences(completed['pypy', 1]['result'], run['result'])))
        report.append(dict(pace=pace, assignment=assignment, arm=arm, enrolled=len(trials), completed=len(completed), repeats=repeats, pairs=pairs))
    arms = []
    for (pace, assignment, arm), left in sorted(cases.items()):
        right = cases.get((pace, assignment, 'edit'))
        if arm != 'hold' or right is None:
            continue
        for key in sorted(left.keys() & right.keys()):
            hold, edit = left[key], right[key]
            if hold['input'] != edit['input']:
                raise ValueError(f'hold and edit use different starts for {pace}/{assignment}/{key}')
            if hold['status'] != 'completed' or edit['status'] != 'completed':
                continue
            def prefix(trial):
                trace = trial['result']['trace'] or []
                return trace[:next((i + 1 for i, stop in enumerate(trace) if stop['label'] == 'cross-side'), 0)]
            if not prefix(hold) or prefix(hold) != prefix(edit):
                raise ValueError(f'hold and edit diverged before treatment for {pace}/{assignment}/{key}')
            arms.append(dict(pace=pace, assignment=assignment, backend=key[0], repeat=key[1], matched_prefix=True))
    return dict(cases=report, failures=failures, hold_edit=arms)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('receipt', type=Path, nargs='+')
    args = parser.parse_args()
    summary = compare(json.loads(path.read_bytes()) for path in args.receipt)
    print(json.dumps(summary, indent=2, sort_keys=True))
    if summary['failures'] or any(check['different'] for row in summary['cases'] for check in row['repeats'] + row['pairs']):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
