"""Disposable stock Goal2 Host transport for the watched parity runner."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo

ASSET = 'bc5e5c04434d31f350eb7803afc3810333393e049d50dde559797a5b068c60ca'
CLOCK = '2026-12-25T08:00:00'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--goal2', type=Path, required=True)
    parser.add_argument('--dat', type=Path, required=True)
    mode = parser.add_subparsers(dest='mode', required=True)
    mode.add_parser('prepare').add_argument('output', type=Path)
    mode.add_parser('serve').add_argument('save', type=Path)
    args = parser.parse_args()
    if sys.implementation.name != 'pypy':
        parser.error('run the stock host under PyPy')
    dat = args.dat.read_bytes()
    if hashlib.sha256(dat).hexdigest() != ASSET:
        parser.error('the authorized game data differs from the fixture pin')
    sys.path.insert(0, str(args.goal2.resolve()))
    from goal2.ui import saves
    from goal2.webapp.host import Host

    with TemporaryDirectory() as temporary:
        folder = Path(temporary)
        (folder / 'GOAL.DAT').write_bytes(dat)
        host = Host(folder)
        try:
            if args.mode == 'prepare':
                args.output.mkdir(parents=True, exist_ok=False)
                for name, team in (('A', 20), ('B', 8)):
                    host.load()
                    host.browse(1990, CLOCK)
                    host.start(team, 'Evaluator')
                    path = saves.write(host.career, folder, name, saved=datetime.fromisoformat(CLOCK).replace(tzinfo=timezone.utc))
                    # Preserve both save entries, with a reproducible outer ZIP timestamp.
                    with ZipFile(path) as source, ZipFile(args.output / f'{name}.g2game', 'x') as target:
                        for member in sorted(source.namelist()):
                            target.writestr(ZipInfo(member), source.read(member))
                return
            shutil.copyfile(args.save, folder / 'save.g2game')
            for line in sys.stdin:
                request, fields = json.loads(line)
                try:
                    if request == 'reload_saved':
                        saved = host.save('Published')
                        shutil.copyfile(saved['file'], folder / 'save.g2game')
                        host = Host(folder)
                        host.load()
                        reply = dict(opened=host.open(), desk=host.desk())
                    elif request == 'reset_source':
                        host.leave()
                        shutil.copyfile(args.save, folder / 'save.g2game')
                        host = Host(folder)
                        host.load()
                        reply = dict(opened=host.open(), desk=host.desk())
                    else:
                        reply = json.loads(host.request(request, json.dumps(fields)))
                except Exception as exc:
                    reply = {'failure': f'{type(exc).__name__}: {exc}'}
                print(json.dumps(reply, separators=(',', ':')), flush=True)
        finally:
            host.leave()


if __name__ == '__main__':
    main()
