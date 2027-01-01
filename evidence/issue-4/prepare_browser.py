"""Create the disposable two-extra Holland browser fixture from registered data."""

import argparse
import json
from pathlib import Path
import shutil
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--goal2', type=Path, required=True)
    parser.add_argument('--dat', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.goal2.resolve()))
    from goal2.engine.original_match.image import Image
    from goal2.game import engine_tables, native_extended
    from goal2.tests.test_webapp_t395 import host_of, new_career

    args.out.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(args.dat, args.out / 'GOAL.DAT')
    shutil.copyfile(new_career(args.out), args.out / 'save.g2game')
    host, ask = host_of(args.out)
    ask('load')
    ask('open')
    campaign = host.career.campaign
    _, pool = native_extended.words(campaign.state)
    records = Image.from_state(campaign.state, engine_tables.load()).players()
    extras = [word for word in pool if records[word][6] and 0 < records[word][14] < 128 and not records[word][16] & 0xA4][:2]
    for index, word in enumerate(extras):
        campaign.fill_extra(index, word)
    print(json.dumps(dict(path=ask('save', name='Bench conformance')['file'], extras=extras)))


if __name__ == '__main__':
    main()
