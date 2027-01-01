"""Read-only Goal2 Lab #4 probes for native owner, original and extra-time rules."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

SOURCE = 'e0afff6751747233f6ab8b9ba73dab0790b7509f15257ed7ae24f528b935657d'


def current(match):
    for event in match.events():
        if event.kind == 'decision':
            return event
    raise AssertionError('Expected another held decision')


def pair(data, excluded=()):
    records = {w: bytes.fromhex(raw) for w, raw in data['player_records']}
    for outgoing in data['eleven']:
        if not outgoing or outgoing in excluded or not records[outgoing][6] or records[outgoing][16] & 0x24:
            continue
        for incoming in data['bench']:
            if not incoming:
                continue
            row = records[incoming]
            if row[6] and 0 < row[14] < 128 and not row[16] & 0xA4:
                return [outgoing, incoming]
    raise AssertionError('No eligible pair')


def budgets(raw, profile, kind, managed):
    from goal2.engine.original_match import Fixture, Image, Match
    from goal2.game.half_time_edit import validate_edit
    from goal2.game.substitutions import owner_budget

    settings = {'substitutions': owner_budget(kind)} if profile == 'owner' else {}
    match = Match(Image.from_savestate(raw), Fixture(7, 19, 39 if kind == 200 else 21, kind),
                  managed=managed, engine='port', live_players=True, delay_byte=0, **settings)
    for _ in range(40):
        event = current(match)
        if event.data['context'] == 'half_time':
            break
        match.answer()
    else:
        raise AssertionError(f'No half-time decision for {profile}/{kind}/{managed}')
    initial = event.data['substitutions_left']
    expected = (255 if kind == 1 else 5) if profile == 'owner' else (5 if kind == 1 else 2)
    assert initial == expected, (profile, kind, managed, initial)
    made, excluded = [], []
    for _ in range(6 if initial == 255 else initial):
        before = event.data
        outgoing, incoming = pair(before, excluded)
        answer = dict(edit_only=True, substitutions=[[outgoing, incoming]])
        validate_edit(before, answer)
        match.answer(**answer)
        event = current(match)
        after = event.data
        assert after['context'] == 'half_time' and after['substitutions_left'] == before['substitutions_left'] - 1
        assert incoming in after['eleven'] and outgoing in after['bench']
        try:
            validate_edit(after, dict(edit_only=True, substitutions=[[incoming, outgoing]]))
        except ValueError:
            pass
        else:
            raise AssertionError('Original bench accepted re-entry')
        excluded.append(incoming)
        made.append(dict(off=outgoing, on=incoming, before=before['substitutions_left'], after=after['substitutions_left']))
    if event.data['substitutions_left'] == 0:
        snapshot = match.save()
        try:
            validate_edit(event.data, dict(edit_only=True, substitutions=[pair(event.data)]))
        except ValueError as exc:
            excess = str(exc)
        else:
            raise AssertionError('Verified adapter admitted an excess exchange')
        assert match.save() == snapshot
    else:
        excess = None
    match.answer()
    resumed = next(iter(match.events()))
    return dict(profile=profile, kind=kind, managed=managed, initial=initial, exchanges=made, excess=excess,
                resumed=dict(kind=resumed.kind, minute=resumed.minute))


def extra_time(raw):
    from goal2.engine.original_match import Fixture, Image, Match, screens
    from goal2.engine.original_match.machine import MEM_SIZE

    match = Match(Image.from_savestate(raw), Fixture(7, 19, 39, 200), managed=7, engine='port', substitutions=5, delay_byte=0)
    stops, changes = [], []
    for event in match.events():
        if event.kind == 'substitution':
            changes.append(dict(minute=event.minute, off=event.data['off'], on=event.data['on']))
        if event.kind != 'decision':
            continue
        if event.data['context'] != 'extra_time':
            match.answer()
            continue
        data = event.data
        if data['half'] == 1:
            players = [122, 133]
        else:
            squad = match._squad(7)
            players = [next(word for word in squad[1:11] if word and match._available(word)),
                       next(word for word in squad[11:] if word and match._available(word) and match._player(word, 6))]
        before = match.save()
        memory = match.m.read(0, MEM_SIZE)
        try:
            match.answer(edit_only=True, substitutions=[players])
        except ValueError as exc:
            refusal = str(exc)
        else:
            raise AssertionError('Expected upstream #685 on this preserved engine')
        assert match.save() == before and match.m.read(0, MEM_SIZE) == memory
        stops.append(dict(half=data['half'], minute=event.minute, native_admission=bool(match.m.rd(screens.SUBS_ALLOWED, 1)),
                          left=data['substitutions_left'], refusal=refusal, pair=players))
        match.answer(substitutions=[players])
    assert [stop['half'] for stop in stops] == [1, 2]
    assert all(any([row['off'], row['on']] == stop['pair'] and row['minute'] == stop['minute'] for row in changes) for stop in stops)
    return dict(stops=stops, exchanges=changes, score=match.result()['score'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--goal2', type=Path, required=True)
    parser.add_argument('--case-image', type=Path, required=True)
    parser.add_argument('--only', choices=('budgets', 'extra-time'))
    parser.add_argument('--profile', choices=('original-friendly', 'original-competitive', 'owner-friendly', 'owner-competitive'))
    args = parser.parse_args()
    sys.path.insert(0, str(args.goal2.resolve()))
    raw = args.case_image.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == SOURCE
    result = dict(source=SOURCE)
    if args.only != 'extra-time':
        profiles = (('original', 1, 7), ('original', 200, 19), ('owner', 1, 19), ('owner', 200, 7))
        result['budgets'] = []
        for profile, kind, managed in profiles:
            if args.profile is None or args.profile == f'{profile}-{"friendly" if kind == 1 else "competitive"}':
                result['budgets'].append(budgets(raw, profile, kind, managed))
                print(f'verified {profile}/{kind}/{managed}', file=sys.stderr, flush=True)
    if args.only != 'budgets' and args.profile is None:
        result['extra_time'] = extra_time(raw)
    assert args.case_image.read_bytes() == raw
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
