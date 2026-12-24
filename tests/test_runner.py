import contextlib
import json
import os
import plistlib
import shutil
import signal
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runner"))
sys.path.insert(0, str(ROOT / "score"))
import engine
import keys
import macos
import run
import usage

import score


class Keys(unittest.TestCase):
    def test_whole_sentence(self):
        words = [{"tl": t} for t in ("ta̍k-kang", "Guân-siau", "tńg--khì", "--ah")]
        self.assertEqual(keys.typed(words, toned=False), "takkangguansiautng--khi--ah")
        self.assertEqual(keys.typed(words, toned=True), "tak8kangguan5siautng2--khi--ah")

    def test_a_separator_goes_between_syllables_but_not_before_a_neutral_one(self):
        words = [{"tl": t} for t in ("ta̍k-kang", "tńg--khì")]
        self.assertEqual(keys.typed(words, toned=True, separator="-"), "tak8-kang-tng2--khi")

    def test_each_form_types_its_own_sentences(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "rows.jsonl").write_text('{"id": "a", "form": "HAN"}\n{"id": "b", "form": "TL"}\n{"id": "c"}\n', encoding="utf-8")
            self.assertEqual([r["id"] for r in run.sentences(Path(d), "TL")], ["b", "c"])


class Killed(BaseException):
    pass


class Person:
    """Someone's learned data and preferences: a made-up folder and domain."""

    def __init__(self, folder: Path, domain: str) -> None:
        self.folder, self.domain, self.data = folder, domain, folder / "data"
        self.mine = {"inputMode": "poj", "size": 18, "flags": [1, 2]}
        self.set_up()

    def set_up(self) -> None:
        for old in self.folder.iterdir():
            shutil.rmtree(old) if old.is_dir() else old.unlink()
        (self.data / "sub").mkdir(parents=True)
        (self.data / "learned.db").write_bytes(b"\0mine")
        (self.data / "sub/font").write_text("x")
        self.isolation().set_preferences(self.mine)
        self.before = macos.tree_digest(self.data)

    def isolation(self) -> macos.Isolation:
        return macos.Isolation({"process": "no-such-process-of-ours", "preferences": self.domain, "data": str(self.data)})

    def is_back(self) -> bool:
        return (macos.tree_digest(self.data) == self.before and self.isolation().preferences() == self.mine
                and not self.isolation().aside.exists())

    def input_method_writes(self, content: bytes) -> None:
        self.data.mkdir(exist_ok=True)
        (self.data / "learned.db").write_bytes(content)

    def forget(self) -> None:
        subprocess.run(["defaults", "delete", self.domain], capture_output=True, check=False)


def killed(left: int, action) -> bool:
    """Runs `action`, dying before its call number `left` of those that change something."""
    remaining = [left]

    def counted(real):
        def call(*args, **kwargs):
            if remaining[0] == 0:
                raise Killed
            remaining[0] -= 1
            return real(*args, **kwargs)
        return call

    owners = [(macos.os, "rename"), (macos.os, "replace"), (macos.shutil, "rmtree"), (macos.subprocess, "run"), (macos.Path, "mkdir")]
    with contextlib.ExitStack() as patches:
        for owner, name in owners:
            patches.enter_context(mock.patch.object(owner, name, counted(getattr(owner, name))))
        try:
            action()
        except Killed:
            return True
    return False


def sweep(job: tuple[int, int]) -> tuple[int, list[tuple[int, int]]]:
    """Kills a run before each of its steps in turn, and the restore after it before its step `second`."""
    first, second = job
    failed, step = [], first
    with tempfile.TemporaryDirectory() as folder:
        person = Person(Path(folder), f"tw.taigikeyboard.ime-benchmark.test{first}-{second}")

        def whole_run():
            isolation = person.isolation()
            isolation.begin()
            isolation.set_preferences({"a": 1})
            isolation.restore()

        def restore():
            if (isolation := person.isolation()).aside.exists():
                isolation.restore()

        while killed(step, whole_run):
            killed(second, restore)
            restore()
            if not person.is_back():
                failed.append((step, second))
            person.set_up()
            step += 2
        person.forget()
    return step, failed


@unittest.skipUnless(sys.platform == "darwin", "macOS preferences")
class SettingAside(unittest.TestCase):
    """The person's data and preferences survive whatever happens."""

    def setUp(self):
        self.person = Person(Path(self.enterContext(tempfile.TemporaryDirectory())), "tw.taigikeyboard.ime-benchmark.test")
        self.addCleanup(self.person.forget)
        self.data = self.person.data

    def test_a_run_starts_from_nothing_and_leaves_no_trace(self):
        run = self.person.isolation()
        run.begin()
        self.assertEqual((self.data.exists(), run.preferences()), (False, {}))
        self.person.input_method_writes(b"")
        with contextlib.closing(sqlite3.connect(self.data / "learned.db")) as db:  # stays open, as a running one keeps it
            db.executescript("PRAGMA journal_mode = DELETE; CREATE TABLE word (id INTEGER PRIMARY KEY AUTOINCREMENT, w TEXT)")
            for _ in range(2):
                db.execute("INSERT INTO word (w) VALUES ('來')")
                db.commit()
                self.assertEqual(run.learned(), 1)
                run.forget()
                self.assertEqual((run.learned(), db.execute("SELECT count(*) FROM word").fetchone()[0]), (0, 0))
        self.assertEqual(run.restore(), [])
        self.assertTrue(self.person.is_back())
        self.assertEqual(sorted(p.name for p in self.person.folder.iterdir()), ["data", "data.ime-benchmark-last-preferences.plist"])

    def test_a_person_without_data_or_preferences_ends_without(self):
        shutil.rmtree(self.data)
        self.person.isolation().set_preferences({})
        run = self.person.isolation()
        run.begin()
        self.person.input_method_writes(b"from the run")
        run.restore()
        self.assertEqual((self.data.exists(), run.preferences()), (False, {}))

    def test_what_a_person_types_after_an_interruption_is_kept(self):
        for had_data in (True, False):
            with self.subTest(had_data=had_data):
                self.person.set_up()
                if not had_data:
                    shutil.rmtree(self.data)
                self.person.isolation().begin()
                self.person.input_method_writes(b"new words of the person")
                second = self.person.isolation()
                with self.assertRaises(macos.RunError):
                    second.begin()
                self.assertFalse(second.active)
                self.assertEqual(len(self.person.isolation().restore()), 2)
                self.assertEqual(self.data.exists(), had_data)
                kept = next(self.person.folder.glob("data.replaced-*/learned.db"))
                self.assertEqual(kept.read_bytes(), b"new words of the person")

    def test_one_at_a_time(self):
        first, second = self.person.isolation(), self.person.isolation()
        first.take_lock()
        with self.assertRaises(macos.RunError):
            second.take_lock()
        first.lock.close()

    def test_never_clears_what_is_not_set_aside(self):
        with self.assertRaises(macos.RunError):
            self.person.isolation().forget()
        run = self.person.isolation()
        run.begin()
        self.person.isolation().restore()  # someone else put it back while the run is on
        with self.assertRaises(macos.RunError):
            run.forget()
        self.assertTrue(self.person.is_back())

    def test_too_many_stops_in_one_login_are_refused(self):
        isolation = self.person.isolation()
        isolation.stops_file = self.person.folder / "stops.json"
        for stops, boot, refused in ((macos.STOPS_ALLOWED - 1, macos.boot(), True), (macos.STOPS_ALLOWED - 1, "another", False)):
            isolation.stops_file.write_text(json.dumps({"boot": boot, "stops": stops}))
            with self.assertRaises(macos.RunError) if refused else contextlib.nullcontext():
                isolation.begin()
        isolation.restore()
        self.assertTrue(self.person.is_back())

    def test_stops_are_counted(self):
        name = "ime-bench-stop"
        copy = self.person.folder / name
        subprocess.run(["cc", "-x", "c", "-o", str(copy), "-"], input=b"#include <unistd.h>\nint main(void) { return sleep(30); }", check=True)
        isolation = self.person.isolation()
        isolation.process, isolation.stops_file = name, self.person.folder / "stops.json"
        for wanted in (1, 2):
            child = subprocess.Popen([str(copy)])
            threading.Thread(target=child.wait, daemon=True).start()
            isolation.stop_input_method()
            self.assertEqual(isolation.stops(), wanted)
        isolation.stop_input_method()
        self.assertEqual(isolation.stops(), 2)

    def test_no_databases_is_an_error(self):
        isolation = self.person.isolation()
        isolation.begin()
        with self.assertRaises(macos.RunError):
            isolation.learned()
        isolation.restore()

    def test_refuses_before_touching_anything(self):
        link = self.person.folder / "link"
        link.symlink_to("data")
        run = self.person.isolation()
        run.data = link
        with self.assertRaises(macos.RunError):
            run.begin()
        run = self.person.isolation()
        with mock.patch.object(run, "preferences", return_value={}), self.assertRaises(macos.RunError), \
                mock.patch.object(macos.Path, "home", return_value=self.person.folder):
            (self.person.folder / "Library/Preferences").mkdir(parents=True)
            (self.person.folder / f"Library/Preferences/{self.person.domain}.plist").write_bytes(plistlib.dumps(self.person.mine))
            run.begin()
        self.assertTrue(self.person.is_back())

    def test_killed_before_any_step_everything_comes_back(self):
        with ProcessPoolExecutor(max_workers=4) as pool:
            for steps, failed in pool.map(sweep, [(first, second) for second in (0, 3, 7, 11) for first in (0, 1)]):
                self.assertEqual(failed, [])
                self.assertGreater(steps, 15)

    def test_a_dead_window_and_more_interrupts_do_not_stop_the_way_back(self):
        isolation = self.person.isolation()
        isolation.begin()
        interrupts = run.Interrupts()
        self.addCleanup(signal.signal, signal.SIGINT, signal.default_int_handler)
        with self.assertRaises(macos.RunError):
            signal.raise_signal(signal.SIGINT)
        self.assertFalse(interrupts.armed)

        def ask(_):
            signal.raise_signal(signal.SIGINT)
            raise ValueError("cut line")

        run.go_back(mock.Mock(ask=ask), isolation, "x", "y")
        self.assertTrue(self.person.is_back())


@unittest.skipUnless(sys.platform == "darwin", "the macOS window")
class Window(unittest.TestCase):
    """Against a stand-in for the window that writes what is typed and turns it into 來 on the confirm key."""

    STAND_IN = """#!/usr/bin/env python3
import json, sys
text = preedit = ""
for line in sys.stdin:
    name, _, rest = line.strip().partition(" ")
    if name == "clear": text = preedit = ""
    elif name == "key" and rest == "space": text, preedit = "來" if preedit else " ", ""
    elif name == "key": preedit += rest
    answer = {"text": text, "preedit": preedit, "focused": True, "trusted": True, "current": rest.split(" ")[0]}
    print(json.dumps(answer), flush=True)
"""

    def host(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        binary = folder / "host"
        binary.write_text(self.STAND_IN)
        binary.chmod(0o755)
        os.utime(binary, (2**31, 2**31))
        self.enterContext(mock.patch.object(macos.Host, "BINARY", binary))
        host = macos.Host()
        self.addCleanup(host.close)
        return host

    def test_every_sentence_starts_with_nothing_learned(self):
        host, log = self.host(), []
        left = iter([3, 2, 0, 0, 1, 1, 0])  # rows found after emptying: a late write shows up and is emptied too
        isolation = mock.Mock(forget=lambda: log.append("forget"), learned=lambda: next(left))
        rows = [{"id": str(i), "words": [{"tl": "lâi"}]} for i in range(3)]
        system = {"source": "ours", "confirm": "space"}
        done, about = run.play(host, system, rows, mock.Mock(away="away", toned=False), "HAN", 0.02, isolation)
        self.assertEqual([(d["output"], d["presses"]) for d in done], [("來", 1)] * 3)
        self.assertEqual((len(log), about["rows_learned_in_warm_up"]), (6, 3))
        isolation.stop_input_method.assert_not_called()

    def test_the_window_is_closed_before_the_input_method_stops(self):
        host = self.host()

        def restore():
            self.assertIsNotNone(host.process.poll())
            return []

        run.go_back(host, mock.Mock(active=True, restore=restore), "previous", "away")

    def test_nothing_set_aside_is_nothing_to_restore(self):
        isolation = mock.Mock(active=True)
        isolation.aside.exists.return_value = False
        run.go_back(self.host(), isolation, "previous", "away")
        isolation.restore.assert_not_called()


@unittest.skipUnless(engine.TaigiKeyboard.SOURCE.exists(), "needs the checkout in build/taigikeyboard")
class Engine(unittest.TestCase):
    def test_writes_what_the_installed_input_method_wrote(self):
        """The five outputs were read from the installed 2026.12.1 (main cb857d80b), typed by run.py on 2026-12-24."""
        system = json.loads((ROOT / "systems/taigikeyboard.json").read_text(encoding="utf-8"))
        rows = [json.loads(line) for line in (ROOT / "sets/tryout/rows.jsonl").read_text(encoding="utf-8").splitlines()]
        done = engine.measure(engine.TaigiKeyboard(system), system, rows, "HL", toned=False)
        seen = ["我今仔日無閒", "伊tī灶跤主飯", "阮明仔載beh去台南", "hōo落kah tsiok大", "囡仔lóng轉去矣"]
        self.assertEqual([d["output"] for d in done], seen + seen[::-1])
        self.assertEqual({(d["left"], d["presses"]) for d in done}, {("", 1)})


MOE = json.loads((ROOT / "systems/taiwanesetaigi.json").read_text(encoding="utf-8"))


@unittest.skipUnless(Path(MOE["app"]).expanduser().exists(), "TaiwaneseTaigi is not installed")
class MinistryEngine(unittest.TestCase):
    def test_leaves_the_persons_learning_alone_and_reports_its_use(self):
        theirs = Path(MOE["data"]).expanduser() / "learn-db.tab"
        before = theirs.read_bytes() if theirs.exists() else None
        with contextlib.closing(engine.Process(engine.TaiwaneseTaigi(MOE), MOE["forms"]["TL"], "macos")) as process:
            self.assertEqual(process.type("gua2")["output"], "guá")
            used = usage.of(process.process.pid)
        self.assertEqual(theirs.read_bytes() if theirs.exists() else None, before)
        self.assertGreater(used["cpu_ms"], 0)
        self.assertGreaterEqual(used["peak_memory_mb"], used["memory_mb"])


FHL = json.loads((ROOT / "systems/taigihakka.json").read_text(encoding="utf-8"))


@unittest.skipUnless(Path(FHL["app"]).expanduser().exists(), "Taigi-Hakka IME is not installed")
class TaigiHakkaEngine(unittest.TestCase):
    def test_converts_a_word_and_leaves_the_persons_files_alone(self):
        def theirs():
            files = [*Path(FHL["data"]).expanduser().rglob("*"), *Path("~/Library/Preferences").expanduser().glob("net.fhl.*")]
            return {f: f.read_bytes() for f in files if f.is_file()}

        before, tested = theirs(), engine.TaigiHakka(FHL)
        for form, want in (("HAN", ["今仔日", "bo", "我欲去"]), ("TL", ["kin-á-ji̍t", "bo", "guá-beh-khì"])):
            with contextlib.closing(engine.Process(tested, FHL["forms"][form], "macos")) as process:
                self.assertEqual([process.type(k)["output"] for k in ("kinajit", "bo", "guabehkhi")], want)
        self.assertEqual(theirs(), before)


class ByWord(unittest.TestCase):
    def test_a_space_goes_between_romanized_words_only(self):
        for words, want in ((["guá ", "beh", "khì"], "guá beh khì"), (["我", "beh", "去"], "我beh去"), (["lâi", "--ah"], "lâi--ah"), (["我", "", "去"], "我去")):
            self.assertEqual(engine.joined(words), want)


class Output(unittest.TestCase):
    def test_cells_survive_the_file(self):
        with tempfile.TemporaryDirectory() as d:
            path, text = Path(d, "x.tsv"), "a\\n\tb\r\n來"
            run.tsv(path, ["output"], [[text]])
            self.assertEqual(score.unescape(path.read_text(encoding="utf-8").split("\n")[1]), text)

    def test_a_form_that_is_off_is_noticed(self):
        self.assertEqual([run.wrong_scripts(*x) for x in (("我beh去", "HL"), ("我欲去", "HL"), ("guá beh khì", "TL"), ("我", "TL"), ("guá", "HAN"))],
                         ["", "no romanization", "", "Hanji and no romanization", "no Hanji and romanization"])


if __name__ == "__main__":
    unittest.main()
