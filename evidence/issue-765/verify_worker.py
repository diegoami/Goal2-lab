"""Local conformance driver for the #765 Goal2 worker candidate."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import hashlib
import json
from os import environ
from pathlib import Path
from queue import Queue
import subprocess
from threading import Thread

from goal2.game.engine_python import worker_command
from goal2.game.native_new_game import Clock, new_games


ADAPTER = '1fa37766840e34e1f51c42ebf2a73b66e76168ea'
DATA_HASH = 'bc5e5c04434d31f350eb7803afc3810333393e049d50dde559797a5b068c60ca'


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def arm(parameters):
    country, mode, state = parameters
    command = worker_command('tools.headless_debug_worker') + [
        '--archaeology', environ['GOAL2_ARCHAEOLOGY'], '--run-id', f'local-765-{country}-{mode}']
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding='utf-8') as child:
        incoming = Queue()

        def receive():
            for line in child.stdout:
                incoming.put(line)
            incoming.put(None)

        reader = Thread(target=receive, daemon=True)
        reader.start()
        index = 0

        def ask(action, **fields):
            nonlocal index
            index += 1
            message = dict(op='season', request=index, action=action, **fields)
            child.stdin.write(json.dumps(message) + '\n')
            child.stdin.flush()
            line = incoming.get(timeout=60)
            if line is None:
                raise RuntimeError(f'debug worker exited before replying to {action}')
            response = json.loads(line)
            if response['request'] != index or not response['ok']:
                raise RuntimeError(response)
            assert response['mode'] == 'debug' and response['backend'] == 'python-port'
            return response

        try:
            assert ask('open', state=state)['observation']['input_hash'] == digest(state)
            assert ask('advance')['observation']['status'] == 'match'
            ask('configure', frames=True)
            stop = ask('next')
            decision = stop['decision']
            pending = stop['events'][-1]['data']
            assert pending['context'] == 'pre_match'
            view = ask('debug_view')['debug']
            assert view['identity']['fixture'] == [9, 1, 8, 20]
            pre = ask('preview', decision=decision)['preview']['state_hash']
            side = view['identity']['slot']
            other_side = 1 - side
            command = dict(view['identity'], action_id='opponent', action='hold')
            if mode == 'set':
                desired = 'full_pitch' if country == 20 else 'half_pitch'
                command.update(action='set_team_tactic', tactic='defence_system', value=desired)
            receipt = ask('debug_submit', command=command)['debug']
            assert receipt == ask('debug_submit', command=command)['debug']
            assert receipt['applications'] == int(mode == 'set')
            assert receipt['after']['teams'][other_side] == receipt['before']['teams'][other_side]
            captain = pending['eleven'][0]
            ask('answer', decision=decision, answer={'captain': captain})
            events = list(stop['events'])
            first_frame = None
            live = None
            for _ in range(1024):
                interval = ask('next', count=1 if first_frame is None else 32)
                events.extend(interval['events'])
                if first_frame is None and interval['frames']:
                    first_frame = interval['frames'][0]
                    live = ask('debug_observe')['debug']['teams']
                    assert live == receipt['after']['teams']
                if interval['decision'] is not None:
                    ask('answer', decision=interval['decision'], answer={})
                if interval['exhausted']:
                    break
            else:
                raise AssertionError('missing completion')
            completed = ask('completed_preview')['result']
            assert first_frame is not None
            audit = ask('debug_audit')['debug']
            reply = ask('resume')
            official, = [r for r in reply['observation']['played_fixtures'] if r['fixture'] == 9]
            assert completed['score'] == official['score']
            assert child.wait(timeout=10) == 0
            return dict(mode='debug', arm=mode, managed=country, fixture=view['identity']['fixture'],
                        input=digest(state), prefix=digest([pre, stop['events'], view['readback']]), captain=captain,
                        applications=receipt['applications'], before=receipt['before']['teams'][side]['tactics'],
                        live=live[side]['tactics'], first_frame=digest(first_frame), native_changes=audit,
                        result=official['score'], events=digest(events), draws=completed['draws_digest'],
                        output=reply['observation']['output_hash'])
        finally:
            if child.poll() is None:
                child.kill()
                child.wait(timeout=10)
            reader.join(timeout=10)


def main():
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    if head != ADAPTER:
        raise ValueError(f'run from the Goal2 adapter checkout at {ADAPTER}')
    data = Path(environ['GOAL2_DEBUG_DAT'])
    data_hash = hashlib.sha256(data.read_bytes()).hexdigest()
    if data_hash != DATA_HASH:
        raise ValueError('the proof requires the registered Goal2 data')
    states = new_games(data, Clock(date(1990, 12, 25), (8, 0, 0, 0)), [(20, 'K Ees'), (8, 'K Ees')])
    starts = list(zip((20, 8), states))
    cases = [(side, mode, state) for side, state in starts for mode in ('hold', 'set')]
    with ThreadPoolExecutor(max_workers=2) as executor:
        reports = list(executor.map(arm, cases + [cases[1]]))
    assert reports[1] == reports[4]
    for hold, edit in (reports[:2], reports[2:4]):
        assert hold['prefix'] == edit['prefix']
        assert hold['captain'] == edit['captain']
        assert hold['live'] != edit['live']
    assert hashlib.sha256(data.read_bytes()).hexdigest() == data_hash
    print(json.dumps(dict(data_sha256=data_hash, backend='python-port', rules='original friendly',
                          adapter=ADAPTER, runs=reports), indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
