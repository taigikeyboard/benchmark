"""macOS: the text field and keyboard (macos_host.swift), and an input method's settings and learned data."""

import contextlib
import fcntl
import hashlib
import json
import os
import platform
import plistlib
import queue
import shutil
import sqlite3
import subprocess
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


# macOS counts each stop as a crash, over the whole login and not per app: at the 10th (2026-12-24) it turned the
# input method off in every open app at once. A run stops it twice, four times if it comes back meanwhile.
STOPS_ALLOWED, STOPS_PER_RUN = 6, 2
ANSWER_TIMEOUT = 15  # s; selecting a source waits up to 10


class RunError(Exception):
    pass


def tree_digest(folder: Path) -> str:
    """One hash over every file's path and content."""
    whole = hashlib.sha256()
    for f in sorted(p for p in folder.rglob("*") if p.is_file()):
        whole.update(f"{f.relative_to(folder)}\0{hashlib.sha256(f.read_bytes()).hexdigest()}\n".encode())
    return whole.hexdigest()


class Host:
    """The window. It is closed while the input method is stopped, so that nothing of ours starts it again."""

    BINARY = ROOT / "build/macos_host"

    def __init__(self) -> None:
        source, binary = HERE / "macos_host.swift", self.BINARY
        if not binary.exists() or binary.stat().st_mtime < source.stat().st_mtime:
            binary.parent.mkdir(exist_ok=True)
            built = subprocess.run(["swiftc", "-O", "-o", str(binary), str(source)], capture_output=True, text=True, check=False)
            if built.returncode:
                raise RunError(f"building the host failed: {built.stderr.strip()[-600:]}")
        self.open()

    def open(self) -> None:
        self.answers, self.owed = queue.SimpleQueue(), 0
        self.process = subprocess.Popen([str(self.BINARY)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1,
                                        start_new_session=True)  # Ctrl-C must leave it alive to switch the source back
        threading.Thread(target=self.listen, args=(self.process, self.answers), daemon=True).start()
        deadline = time.monotonic() + 15
        while not (state := self.ask("state"))["focused"]:
            if time.monotonic() > deadline:
                self.close()
                raise RunError("the window never got the keyboard focus; is the screen locked?")
            self.ask("present")
            time.sleep(0.2)
        if not state["trusted"]:
            app = self.ask("permit")["app"]
            time.sleep(1)  # the system's question is up before the window that caused it goes
            self.close()
            raise RunError(f"macOS lets only allowed apps press keys, and this one is not yet:\n  {app}\n"
                           "Turn it on in System Settings > Privacy & Security > Accessibility, then run this again")

    @staticmethod
    def listen(process: subprocess.Popen, answers: queue.SimpleQueue) -> None:
        for line in process.stdout:
            answers.put(line)
        answers.put("")

    def ask(self, command: str) -> dict:
        """The answer to this command: one still owed to a command that Ctrl-C cut short is read and dropped."""
        line = ""
        with contextlib.suppress(OSError, queue.Empty):
            self.owed += 1
            self.process.stdin.write(command + "\n")
            while self.owed:
                if not (line := self.answers.get(timeout=ANSWER_TIMEOUT)):
                    break
                self.owed -= 1
        try:
            answer = json.loads(line)
        except ValueError:
            answer = {"error": "the host window is gone or does not answer"}
        if "error" in answer:
            raise RunError(answer["error"])
        return answer

    def close(self) -> None:
        try:
            self.process.stdin.close()
            self.process.wait(timeout=5)
        except (OSError, subprocess.TimeoutExpired):
            self.process.kill()


def write_whole(path: Path, content: bytes) -> None:
    """On disk completely, or not at all."""
    part = path.with_name(path.name + ".part")
    with part.open("wb") as f:
        f.write(content)
        f.flush()
        os.fsync(f.fileno())
    os.replace(part, path)


def boot() -> str:
    return subprocess.run(["sysctl", "-n", "kern.boottime"], capture_output=True, text=True, check=True).stdout.split(",")[0]


def turned_off(since: str) -> list[str]:
    """The apps in which macOS turned an input method off since then ("YYYY-MM-DD HH:MM:SS")."""
    found = subprocess.run(["/usr/bin/log", "show", "--start", since, "--style", "ndjson", "--predicate",
                            'eventMessage CONTAINS "The Input Method" AND eventMessage CONTAINS "has crashed"'],
                           capture_output=True, text=True, check=True, timeout=90).stdout
    lines = [json.loads(line) for line in found.splitlines() if line.startswith("{")]
    return sorted({Path(x["processImagePath"]).name for x in lines if "processImagePath" in x} - {"macos_host", "log"})


class Isolation:
    """Runs an input method on default settings with nothing learned, and puts the person's own back.

    Their data folder is moved, never opened, to `<folder>.ime-benchmark-aside` beside it, with a copy of their
    preferences. What this process did not make itself it never deletes: `restore` after an interruption
    renames whatever stands in the way. One lock per input method covers a whole run or restore."""

    def __init__(self, system: dict) -> None:
        self.process, self.domain = system["process"], system["preferences"]
        self.data = Path(system["data"]).expanduser()
        self.aside = self.data.with_name(self.data.name + ".ime-benchmark-aside")
        self.active = False  # whether this process is the one that set the data aside
        self.lock = None
        self.stops_file = ROOT / "build/stops.json"

    def take_lock(self) -> None:
        self.lock = self.data.with_name(self.data.name + ".ime-benchmark-lock").open("w")
        try:
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            self.lock.close()
            raise RunError(f"another run or restore of {self.domain} is on") from None

    def stop_input_method(self) -> None:
        """macOS starts it again with the next key typed under it."""
        deadline, stopped = time.monotonic() + 5, set()
        try:
            while running := subprocess.run(["pgrep", "-x", self.process], capture_output=True, text=True, check=False).stdout.split():
                if time.monotonic() > deadline:
                    raise RunError(f"{self.process} does not stop; switch to another input source and try again")
                stopped.update(running)
                subprocess.run(["pkill", "-x", self.process], check=False)
                time.sleep(0.05)
        finally:
            if stopped:
                with contextlib.suppress(OSError):  # the count never keeps the data from coming back
                    self.stops_file.parent.mkdir(exist_ok=True)
                    self.stops_file.write_text(json.dumps({"boot": boot(), "stops": self.stops() + len(stopped)}))

    def stops(self) -> int:
        """How often runs stopped it since the computer started."""
        try:
            kept = json.loads(self.stops_file.read_text())
        except (OSError, ValueError):
            return 0
        return kept["stops"] if kept["boot"] == boot() else 0

    def preferences(self) -> dict:
        """`defaults` reports success for a domain it cannot find or a file it cannot write, so the content is
        what counts: it comes through the pipe and is parsed here."""
        return plistlib.loads(subprocess.run(["defaults", "export", self.domain, "-"], capture_output=True, check=True).stdout)

    def set_preferences(self, values: dict) -> None:
        subprocess.run(["defaults", "delete", self.domain], capture_output=True, check=False)
        if values:
            subprocess.run(["defaults", "import", self.domain, "-"], input=plistlib.dumps(values), check=True)
        if self.preferences() != values:
            raise RunError(f"the preferences of {self.domain} did not take")

    def begin(self) -> None:
        if self.aside.exists():
            raise RunError(f"{self.aside} holds data of an interrupted run; run `runner/run.py --restore` first")
        if self.stops() + STOPS_PER_RUN > STOPS_ALLOWED:
            raise RunError(f"runs stopped {self.process} {self.stops()} times since this computer started; at about 10 macOS turns "
                           "it off in every app. Restart the computer, then run this again")
        if self.data.is_symlink():
            raise RunError(f"{self.data} is a link; setting it aside is only written for a real folder")
        self.stop_input_method()
        mine, self.had_data = self.preferences(), self.data.exists()
        file = Path.home() / "Library/Preferences" / f"{self.domain}.plist"
        if not mine and file.exists() and plistlib.loads(file.read_bytes()):
            raise RunError(f"the preferences of {self.domain} read as empty, but {file} is not")
        ready = self.aside.with_name(self.aside.name + ".new")
        if ready.exists():
            shutil.rmtree(ready)  # copies only: an earlier run ended before it moved anything
        ready.mkdir()
        write_whole(ready / "preferences.plist", plistlib.dumps(mine))
        write_whole(ready / "note.json", json.dumps({"had_data": self.had_data}).encode())
        self.active = True
        os.rename(ready, self.aside)
        if self.had_data:
            os.rename(self.data, self.aside / "data")
            self.stop_input_method()  # one that came back meanwhile could still write into the moved folder
            write_whole(self.aside / "digest", tree_digest(self.aside / "data").encode())
        self.set_preferences({})

    def forget(self) -> None:
        """Empties what the input method learned, while it runs (see STOPS_ALLOWED). It reads its databases again
        for every candidate list."""
        self.each_table("DELETE FROM")

    def learned(self) -> int:
        """Rows in its databases."""
        return sum(cursor[0] for cursor in self.each_table("SELECT count(*) FROM"))

    def each_table(self, statement: str) -> list[tuple]:
        self.check_aside()
        if not (files := sorted(self.data.glob("*.db"))):
            raise RunError(f"no databases in {self.data}; does it keep what it learns elsewhere?")
        rows = []
        try:
            for file in files:
                with contextlib.closing(sqlite3.connect(file, timeout=2)) as db:
                    tables = db.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'").fetchall()
                    with db:
                        for (table,) in tables:
                            rows += db.execute(f'{statement} "{table}"').fetchall()
        except sqlite3.Error as e:
            raise RunError(f"{file.name}: {e}") from e
        return rows

    def check_aside(self) -> None:
        if not self.active or not (self.aside / "note.json").exists() or (self.aside / "data").exists() != self.had_data:
            raise RunError("refusing to clear data: the person's own is not set aside by this run")

    def restore(self) -> list[str]:
        """Puts everything back; can be run again after an interruption at any point. Returns what a person
        should know."""
        notes = []
        mine = plistlib.loads((self.aside / "preferences.plist").read_bytes())  # readable before anything is replaced
        had_data = json.loads((self.aside / "note.json").read_bytes())["had_data"]
        saved, digest = self.aside / "data", self.aside / "digest"
        stamp = time.strftime("%Y%m%d-%H%M%S")
        self.stop_input_method()
        for _ in range(5):
            in_the_way = self.data.exists() and (saved.exists() or not had_data)
            try:
                if in_the_way and self.active:
                    shutil.rmtree(self.data)
                elif in_the_way:
                    kept = self.data.with_name(f"{self.data.name}.replaced-{stamp}-{time.monotonic_ns()}")
                    os.rename(self.data, kept)
                    notes.append(f"what was written since the interruption is kept in {kept}")
                if not saved.exists():
                    break
                if digest.exists() and tree_digest(saved) != digest.read_text():
                    notes.append("the learned data changed after it was set aside; it was put back as it is now")
                os.rename(saved, self.data)
            except OSError:  # the input method came back and made its folder again
                pass
            self.stop_input_method()
        if saved.exists():
            raise RunError(f"{self.data} keeps coming back; the person's own data is safe in {saved}")
        if (now := self.preferences()) != mine:
            if not self.active:
                kept = self.data.with_name(f"{self.data.name}.replaced-{stamp}.plist")
                write_whole(kept, plistlib.dumps(now))
                notes.append(f"the preferences found are kept in {kept}")
            self.set_preferences(mine)
        write_whole(self.data.with_name(self.data.name + ".ime-benchmark-last-preferences.plist"), plistlib.dumps(mine))
        done = self.aside.with_name(self.aside.name + f".done-{time.monotonic_ns()}")
        os.rename(self.aside, done)
        shutil.rmtree(done)
        self.active = False
        return notes


def describe(system: dict) -> dict:
    """What exactly was tested."""
    out = {"os": f"macOS {platform.mac_ver()[0]}", "machine": platform.machine()}
    if app := system.get("app"):
        folder = Path(app).expanduser()
        with (folder / "Contents/Info.plist").open("rb") as f:
            info = plistlib.load(f)
        out |= {"version": info["CFBundleShortVersionString"] + (f" (main {system['commit']})" if "commit" in system else ""), "build": info.get("CFBundleVersion", ""), "app_sha256": tree_digest(folder)}
        if system.get("app_sha256", out["app_sha256"]) != out["app_sha256"]:
            raise RunError(f"{folder} is not the build the system file names ({system.get('commit', system['app_sha256'][:12])})")
    else:
        out["version"] = platform.mac_ver()[0]
    return out
