"""Types a set through one installed input method and keeps what it wrote.

  uv run python runner/run.py systems/<name>.json --form HAN HL TL [--toned] [--set sets/c2] [--out results/c2]
  uv run python runner/run.py --restore       after an interrupted run: the person's own data back

The computer cannot be used meanwhile: the window takes the keyboard, and the run stops when it loses it.
No candidate is ever chosen: after the keys, only the confirm key, until nothing is left composing. Writes
<out>/<platform>/<system>/<form>[-toned]/ out.tsv, times.tsv, meta.json, manifest.sha256.
"""

import argparse
import contextlib
import datetime
import hashlib
import json
import signal
import sys
import time
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import keys
import macos

ROOT = Path(__file__).resolve().parents[1]
TYPED_QUIET = 0.5  # s the field and composition stay the same before the confirm key
COMMIT_QUIET, COMMIT_QUIET_SLOW = 0.2, 0.5  # and before the text is read
KEY_GAP = 0.01
CONFIRM_TIMEOUT, SETTLE_TIMEOUT = 2.0, 10.0
CONFIRM_LIMIT = 60
FORGET_QUIET, FORGET_TRIES = 0.15, 20
AWAY = 0.4  # s on the other input source: a shorter visit may go unseen, and the last word stays in memory for 10 s
SETTINGS_QUIET = 0.5  # s for a running input method to see a changed setting
# Never in a set: they show that the input method is on and converting before the first sentence counts.
WARM_UP = [[{"tl": "guá"}, {"tl": "beh"}, {"tl": "khì"}], [{"tl": "to-siā"}, {"tl": "lí"}]]


def plain_date(value):
    """JSON has no dates; preferences do."""
    is_date = isinstance(value, str) and value[:1].isdigit() and value.endswith("Z")
    return datetime.datetime.fromisoformat(value).replace(tzinfo=None) if is_date else value


class LateChange(Exception):
    """A text read after the short wait changed later: the whole run is repeated with the long one."""


class Typist:
    def __init__(self, host, confirm: str | None, settle: float) -> None:
        self.host, self.confirm, self.settle = host, confirm, settle

    def seen(self) -> tuple[str, str]:
        state = self.host.ask("state")
        if not state["focused"]:
            raise macos.RunError("the benchmark's window lost the keyboard focus")
        return state["text"], state["preedit"]

    def quiet(self, seconds: float) -> tuple[str, str]:
        """The field once it has stayed the same this long."""
        last, since, start = self.seen(), time.monotonic(), time.monotonic()
        while time.monotonic() - since < seconds:
            if time.monotonic() - start > SETTLE_TIMEOUT:
                raise macos.RunError("the field never stopped changing")
            time.sleep(0.02)
            if (now := self.seen()) != last:
                last, since = now, time.monotonic()
        return last

    def press_confirm(self) -> bool:
        before, start = self.seen(), time.monotonic()
        self.host.ask(f"key {self.confirm}")
        while time.monotonic() - start < CONFIRM_TIMEOUT:
            if self.seen() != before:
                return True
            time.sleep(0.01)
        return False

    def sentence(self, typed: str, check_late: bool) -> dict:
        self.host.ask("clear")
        if self.seen() != ("", ""):
            raise macos.RunError("the field does not empty")
        start, presses = time.monotonic(), 0
        for c in typed:
            self.host.ask(f"key {c}")
            time.sleep(KEY_GAP)
        _, shown = self.quiet(TYPED_QUIET if self.confirm else self.settle)
        while self.confirm and presses < CONFIRM_LIMIT:
            changed = self.press_confirm()
            presses += 1
            if not changed or not self.quiet(self.settle)[1]:
                break
        text, left = self.quiet(self.settle)
        if check_late:
            time.sleep(max(0.0, COMMIT_QUIET_SLOW - self.settle))
            if self.seen() != (text, left):
                raise LateChange
        return {"output": text, "left": left, "shown": shown, "presses": presses,
                "ms": round((time.monotonic() - start) * 1000)}


def wrong_scripts(text: str, form: str) -> str:
    """What the output of a form lacks, or has and should not."""
    han = any("\u3400" <= c <= "\u9fff" for c in text)
    letters = any(unicodedata.name(c, "").startswith("LATIN") for c in text)
    return " and ".join(("no " if wanted else "") + name for name, wanted, there in (
        ("Hanji", form != "TL", han), ("romanization", form != "HAN", letters)) if wanted != there)


def tsv(path: Path, header: list[str], lines: list[list]) -> None:
    def cell(x) -> str:
        return str(x).replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n").replace("\r", "\\r")

    path.write_text("".join("\t".join(map(cell, line)) + "\n" for line in [header, *lines]), encoding="utf-8")


def play(host, system: dict, rows: list[dict], a: argparse.Namespace, form: str, settle: float, isolation) -> tuple[list[dict], dict]:
    typist = Typist(host, system.get("confirm"), settle)
    probe = " probe" if system.get("confirm") else ""

    def attach() -> None:
        """Leaves the input method and comes back: its session, with the last word in it, ends in between."""
        host.ask("clear")
        if isolation:
            host.ask(f"select {a.away}")
            time.sleep(AWAY)
        if (now := host.ask(f"select {system['source']}{probe}")["current"]) != system["source"]:
            raise macos.RunError(f"{now} stayed on instead of {system['source']}")

    def fresh() -> None:
        """What the sentence before taught is written a moment after it is confirmed, so: empty, and look again."""
        attach()
        for _ in range(FORGET_TRIES):
            isolation.forget()
            time.sleep(FORGET_QUIET)
            if not isolation.learned():
                return
        raise macos.RunError("what the input method learned does not stay empty")

    attach()
    warm = []
    for words in WARM_UP:
        typed = keys.typed(words, toned=a.toned)
        warm.append(typist.sentence(typed, False)["output"])
        if (warm[-1] == typed) != system.get("control", False):
            raise macos.RunError(f"warm-up: {typed} gave {warm[-1]!r}")
    if not system.get("control") and (wrong := wrong_scripts("".join(warm), form)):
        print(f"warning: the warm-up {warm} has {wrong}; is {form} output on?", file=sys.stderr)
    time.sleep(COMMIT_QUIET_SLOW)
    about = {"warm_up": warm} | ({"rows_learned_in_warm_up": isolation.learned()} if isolation else {})
    out = []
    for i, row in enumerate(rows):
        if isolation:
            fresh()
        typed = keys.typed(row["words"], toned=a.toned)
        got = typist.sentence(typed, settle < COMMIT_QUIET_SLOW and i % 10 == 0)
        out.append({"id": row["id"], "keys": typed} | got)
        print(f"\r{i + 1}/{len(rows)}", end="", file=sys.stderr, flush=True)
    print(file=sys.stderr)
    return out, about


def restore_all(files: list[Path]) -> None:
    """Every system that has something set aside; one that fails does not keep the others from coming back."""
    found, failed = 0, 0
    for file in files:
        system = json.loads(file.read_text(encoding="utf-8"))
        if "data" not in system or not (isolation := macos.Isolation(system)).aside.exists():
            continue
        found += 1
        try:
            isolation.take_lock()
            print(f"{system['name']}: restored", *isolation.restore(), sep="\n  ")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"{system['name']}: NOT restored: {e}\n  your data is safe in {isolation.aside}; try again")
    if not found:
        print("nothing was set aside; for a system file outside systems/, name it: run.py <file> --restore")
    if failed:
        raise SystemExit(1)


class Interrupts:
    """Ctrl-C and the like stop a run once; what follows, the way back, cannot be stopped by another."""

    def __init__(self) -> None:
        self.armed = True
        for number in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            signal.signal(number, self.stop)

    def stop(self, *_) -> None:
        if self.armed:
            self.armed = False
            raise macos.RunError("interrupted")


def go_back(host, isolation, previous: str, away: str) -> None:
    """The person's data, then their input source. Trouble with the window never keeps the data from coming back."""
    try:
        if isolation and isolation.active and isolation.aside.exists():
            with contextlib.suppress(Exception):
                host.ask(f"select {away}")
            host.close()
            try:
                for note in isolation.restore():
                    print(note, file=sys.stderr)
            except BaseException:
                print(f"YOUR DATA IS NOT BACK YET. It is safe in {isolation.aside}\nRun: uv run python runner/run.py --restore",
                      file=sys.stderr)
                raise
    finally:
        with contextlib.suppress(Exception):
            if host.process.poll() is not None:
                host.open()
            host.ask(f"select {previous}")
        host.close()


def set_version(folder: Path) -> dict:
    return {"set": folder.name, "set_sha256": hashlib.sha256((folder / "rows.jsonl").read_bytes()).hexdigest()}


def sentences(folder: Path, form: str) -> list[dict]:
    """The sentences to type for a form: in c1 every one, from c2 on each form has its own."""
    rows = [json.loads(line) for line in (folder / "rows.jsonl").read_text(encoding="utf-8").splitlines()]
    return [r for r in rows if r.get("form", form) == form]


def save(folder: Path, done: list[dict], meta: dict) -> None:
    folder.mkdir(parents=True)
    columns = ["id", "keys", "shown", "output", "left", "presses"]
    tsv(folder / "out.tsv", columns, [[d[k] for k in columns] for d in done])
    tsv(folder / "times.tsv", ["id", "ms"], [[d["id"], d["ms"]] for d in done])
    (folder / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (folder / "manifest.sha256").write_text("".join(
        f"{hashlib.sha256((folder / n).read_bytes()).hexdigest()}  {n}\n" for n in ("meta.json", "out.tsv", "times.tsv")), encoding="utf-8")
    print(f"{meta['form']}: {len(done)} sentences -> {folder}")


def say_where_turned_off(since: str) -> None:
    try:
        apps = macos.turned_off(since)
    except Exception as e:  # noqa: BLE001
        print(f"could not check whether the input method still works in other apps: {e}", file=sys.stderr)
        return
    if apps:
        print(f"macOS TURNED THE INPUT METHOD OFF in: {', '.join(apps)}\nRestart the computer to type with it again.", file=sys.stderr)
    else:
        print("macOS turned the input method off in no app")


def measure(host, system: dict, rows: list[dict], a: argparse.Namespace, form: str, folder: Path, isolation, before: dict) -> None:
    """One form: its setting, the whole set, and the files."""
    settings = {k: plain_date(v) for k, v in (system.get("quiet", {}) | system["forms"][form]).items()}
    started = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    if isolation:
        host.ask(f"select {a.away}")
        isolation.set_preferences(settings)
        time.sleep(SETTINGS_QUIET)
    settle = COMMIT_QUIET
    try:
        done, about = play(host, system, rows, a, form, settle, isolation)
    except LateChange:
        settle = COMMIT_QUIET_SLOW
        print("a text changed after it was read: again with the long wait", file=sys.stderr)
        done, about = play(host, system, rows, a, form, settle, isolation)
    if macos.describe(system) != before:
        raise macos.RunError("the input method was replaced during the run")

    control = system.get("control", False)
    save(folder, done, {"name": system["name"], "platform": "macos", "form": form, "toned": a.toned, "confirm_by": system["confirm_by"],
                        "control": control, "settings": {k: str(v) if isinstance(v, datetime.datetime) else v for k, v in settings.items()},
                        "confirm": system.get("confirm"), "learned_data": "emptied before every sentence" if isolation else "none",
                        "commit_quiet_s": settle, "started": started} | set_version(a.set) | about | before)
    if control:
        wrong = [d for d in done if d["output"] != d["keys"]]
        for d in wrong:
            print(f"{d['id']}: typed {d['keys']!r}, read {d['output']!r}")
        print(f"control: {len(done) - len(wrong)}/{len(done)} read back as typed")
        if wrong:
            raise macos.RunError("the control failed")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("system", type=Path, nargs="?")
    p.add_argument("--form", choices=("TL", "HAN", "HL"), nargs="+")
    p.add_argument("--toned", action="store_true")
    p.add_argument("--set", type=Path, default=ROOT / "sets/c2")
    p.add_argument("--out", type=Path, help="default: results/<name of the set>")
    p.add_argument("--away", default="com.apple.keylayout.ABC", help="an input source to leave to between sentences")
    p.add_argument("--restore", action="store_true")
    a = p.parse_args()
    if a.restore:
        return restore_all([a.system] if a.system else sorted((ROOT / "systems").glob("*.json")))
    if not a.system or not a.form:
        p.error("a system file and --form are needed")
    system = json.loads(a.system.read_text(encoding="utf-8"))
    if system["confirm_by"] != "sentence" or system["keys"] != "TL":
        p.error("only whole sentences and TL keys are written so far")
    if "data" not in system and not system.get("control"):
        p.error("where does it keep what it learns? (`data`, `process`, `preferences`)")
    if missing := set(a.form) - set(system["forms"]):
        p.error(f"{system['name']} has no {', '.join(missing)} output")
    out = a.out or ROOT / "results" / a.set.name
    folders = {form: out / "macos" / a.system.stem / (form + ("-toned" if a.toned else "")) for form in a.form}
    if done := [form for form, folder in folders.items() if folder.exists()]:
        print(f"already there, never overwritten: {', '.join(done)}")
        folders = {form: folder for form, folder in folders.items() if form not in done}
    if not folders:
        return
    before = macos.describe(system)

    isolation = macos.Isolation(system) if "data" in system else None
    if isolation:
        isolation.take_lock()
    began = time.strftime("%Y-%m-%d %H:%M:%S")
    host = macos.Host()
    previous = host.ask("current")["current"]
    interrupts = Interrupts()
    try:
        try:
            enabled = host.ask("sources")["sources"]
            for wanted in [system["source"], *([a.away] if isolation else [])]:
                if wanted not in enabled:
                    raise macos.RunError(f"{wanted} is not an enabled input source; enabled: {', '.join(enabled)}")
            if isolation:
                host.ask(f"select {a.away}")
                host.close()
                isolation.begin()
                host.open()
            for form, folder in folders.items():
                measure(host, system, sentences(a.set, form), a, form, folder, isolation, before)
        finally:
            interrupts.armed = False
    finally:  # apart, so that a signal in the line above still ends here
        try:
            go_back(host, isolation, previous, a.away)
        finally:
            if isolation:
                say_where_turned_off(began)


if __name__ == "__main__":
    try:
        main()
    except macos.RunError as e:
        raise SystemExit(f"stopped: {e}") from None
