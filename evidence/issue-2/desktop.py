"""Probe the real PySide6 window and its retained native match over the desktop pipe."""
import argparse
import json
from pathlib import Path
import shutil
import tempfile
import time

from PySide6 import __version__ as qt_version
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from goal2.desktop import data_setup
from goal2.ui.window import Window


def settings(view, human, opponent):
    return {
        'decision': view.decision,
        'state_sha256': view.state_hash,
        'human_mask': view.countries[human][0x2D],
        'opponent_mask': view.countries[opponent][0x2D],
    }


def probe(window, app):
    keycodes = Qt.Key

    def press(key):
        QTest.keyClick(window, key)
        app.processEvents()

    def until(check):
        deadline = time.monotonic() + 120
        while not check():
            if time.monotonic() >= deadline:
                raise TimeoutError(type(window.current()).__name__)
            QTest.qWait(20)

    def screen(name):
        return type(window.current()).__name__ == name

    window.start()
    press(keycodes.Key_Return)
    desk = window.current()
    desk.play_next_game()
    day = desk.native_round
    until(lambda: day.phase == 'before_results')
    press(keycodes.Key_Return)
    until(lambda: screen('MenuScreen'))
    menu = window.current()
    if menu.day.watch is None and menu.day.asks_watch(menu.model, menu.day.fixture):
        press(keycodes.Key_Y)
    flow = day.prematch
    controller = flow.controller
    view = controller.view
    human = controller.managed_country
    opponent, = set(view.sides) - {human}
    before = settings(view, human, opponent)

    # The normal arrow navigation reaches the opposing tactics view. Enter has
    # no edit to perform there.
    press(keycodes.Key_Left if opponent == menu.home_country else keycodes.Key_Right)
    press(keycodes.Key_Return)
    assert screen('CountryTacticsScreen')
    opponent_view = window.current()
    opponent_words = dict(opponent_view.lines())
    press(keycodes.Key_Return)
    assert window.current() is opponent_view and dict(opponent_view.lines()) == opponent_words
    press(keycodes.Key_Escape)
    assert window.current() is menu

    # The test takes delivery of just these replies instead of giving unsolicited
    # packets to the UI controller. All writes still use the real desktop process.
    flow.timer.stop()
    try:
        assert flow.replies.empty() and controller.status == 'ready'
        engine = day.native.shared.engine
        engine.season_request('answer', decision=view.decision, answer={
            'edit_only': True, 'country': opponent,
            'tactics': {5: not bool(before['opponent_mask'] & 16)},
        })
        until(lambda: not flow.replies.empty())
        kind, refused = flow.replies.get_nowait()
        assert kind == 'season_error' and not refused['lost']
        assert refused['error'] == 'SeasonRequestError: invalid season answer'
        engine.season_request('preview', decision=view.decision)
        until(lambda: not flow.replies.empty())
        kind, packet = flow.replies.get_nowait()
        assert kind == 'season' and packet['preview']['state_hash'] == before['state_sha256']
        assert packet['preview']['decision'] == before['decision']
    finally:
        flow.timer.start()

    press(keycodes.Key_T)
    assert screen('TeamTacticsScreen')
    own = window.current()
    before_word = own.lines()[0][1]
    press(keycodes.Key_Return)
    until(lambda: controller.status == 'ready' and controller.view.decision != view.decision)
    assert own.lines()[0][1] != before_word and not own.pending
    after_word = own.lines()[0][1]
    human_edit = settings(controller.view, human, opponent)
    assert human_edit['human_mask'] == before['human_mask'] ^ 16
    assert human_edit['opponent_mask'] == before['opponent_mask']

    press(keycodes.Key_Escape)
    until(lambda: screen('MenuScreen'))
    menu = window.current()
    menu.highlight(menu.options.index(menu.play))
    press(keycodes.Key_Return)
    until(lambda: screen('ChooseScreen'))
    press(keycodes.Key_C)
    until(lambda: day.phase == 'playing' and len(day.pitch.controller.driver.frames) >= 12)
    return {
        'result': 'blocked', 'qt': qt_version,
        'fixture': {'sides': list(view.sides), 'human': human, 'opponent': opponent,
                    'kind': flow.fixture.kind, 'index': flow.fixture.index},
        'before': before, 'opponent_ui_word': opponent_words['defence system'],
        'opponent_screen': type(opponent_view).__name__, 'opponent_enter_unchanged': True,
        'worker_refusal': refused['error'], 'worker_lost': refused['lost'],
        'same_retained_preview': True, 'human_edit': human_edit,
        'human_word_before': before_word, 'human_word_after': after_word,
        'human_captain_prompt': True, 'live_frames_after_kickoff': len(day.pitch.controller.driver.frames),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('goal_dat', type=Path)
    parser.add_argument('save', type=Path)
    parser.add_argument('scratch', type=Path)
    args = parser.parse_args()
    app = QApplication([])
    with tempfile.TemporaryDirectory(dir=args.scratch) as root:
        target = data_setup.paths(Path(root))
        target.data.mkdir(parents=True, exist_ok=True)
        target.saves.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(args.goal_dat, target.data / 'GOAL.DAT')
        shutil.copyfile(args.save, target.saves / args.save.name)
        window = Window(target)
        window.show()
        try:
            print(json.dumps(probe(window, app), indent=2))
        finally:
            window.leave()
            window.deleteLater()
            app.processEvents()


if __name__ == '__main__':
    main()
