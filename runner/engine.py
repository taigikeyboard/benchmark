"""Types a set into an input method's own engine, with no window or permission; and measures what the engine uses.

  uv run python runner/engine.py systems/<name>.json --form HAN HL TL [--toned] [--by-word] [--set sets/c2] [--out results/c2]
  uv run python runner/engine.py systems/<name>.json --performance

Every scored sentence gets a new process and an empty data folder. Writes the same files as run.py, in
<out>/engine/<system>/<form>[-toned][-word]/, or performance.json beside them.

`"engine": "taigikeyboard"`: built from the checkout in build/taigikeyboard, at the system file's `commit`:
  git clone https://github.com/taigikeyboard/taigikeyboard build/taigikeyboard && git -C build/taigikeyboard checkout <commit>
Its core is shared by macOS, Windows and Linux: each sentence is typed as all three, and a set on which they differ is refused.
`"engine": "taiwanesetaigi"`: the framework inside the installed app.
`"engine": "taigihakka"`: a copy of the installed app, in build/, with runner/engines/taigihakka loaded into it.

--by-word types and confirms one word of the standard answer at a time, in an emptied text field. That gives away where
the words end, so score.py keeps it apart from whole sentences.
"""

import argparse
import contextlib
import hashlib
import json
import os
import platform
import plistlib
import re
import shutil
import statistics
import subprocess
import tempfile
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import keys
import macos
import run
import usage

ROOT = Path(__file__).resolve().parents[1]
ENGINES = Path(__file__).resolve().parent / "engines"
RESOURCE_RUNS, START_RUNS = 3, 15


def output_of(command: list, **options) -> str:
    done = subprocess.run([str(c) for c in command], capture_output=True, text=True, check=False, **options)
    if done.returncode:
        raise macos.RunError(f"{command[0]} failed:\n{done.stderr[-2000:]}")
    return done.stdout.strip()


class TaigiKeyboard:
    SOURCE = ROOT / "build/taigikeyboard"
    PLATFORMS = ("macos", "windows", "linux")

    def __init__(self, system: dict) -> None:
        source = self.SOURCE
        if not source.exists():
            raise macos.RunError(f"no checkout in {source}; see the top of runner/engine.py")
        commit = output_of(["git", "-C", source, "rev-parse", "HEAD"])
        if not commit.startswith(system["commit"]):
            raise macos.RunError(f"{source} is at {commit[:9]}, the system file names {system['commit']}")
        if changed := output_of(["git", "-C", source, "status", "--porcelain"]):
            raise macos.RunError(f"{source} has changes of its own:\n{changed}")
        # Run from the checkout, so that its rust-toolchain.toml picks the compiler it ships with.
        output_of(["cargo", "build", "--release", "--locked", "--manifest-path", ENGINES / "taigikeyboard/Cargo.toml"], cwd=source,
                  env=os.environ | {"CARGO_TARGET_DIR": str(ROOT / "build/engine")})
        self.program, self.dictionaries = ROOT / "build/engine/release/taigikeyboard-engine", source / "assets/dictionaries"
        version = json.loads(output_of(["cargo", "metadata", "--format-version", "1", "--no-deps", "--manifest-path",
                                        source / "desktop/Cargo.toml"], cwd=source))["packages"][0]["version"]
        self.about = {"version": f"{version} (main {commit[:9]})", "commit": commit, "dictionaries_sha256": macos.tree_digest(self.dictionaries),
                      "rustc": output_of(["rustc", "--version"], cwd=source), "same_on": list(self.PLATFORMS)}

    def command(self, settings: dict, data: Path, on: str) -> tuple[list, dict]:
        given = {"dictionaries": str(self.dictionaries), "data": str(data), "platform": on, "settings": settings, "confirm": " "}
        return [self.program, json.dumps(given)], {}


class TaiwaneseTaigi:
    PLATFORMS = ("macos",)

    def __init__(self, system: dict) -> None:
        app = Path(system["app"]).expanduser()
        frameworks, build = app / "Contents/Frameworks", ROOT / "build/taiwanesetaigi"
        build.mkdir(parents=True, exist_ok=True)
        source, self.program = ENGINES / "taiwanesetaigi", build / "taiwanesetaigi-engine"
        output_of(["swiftc", "-Onone", "-parse-as-library", "-module-name", "TailoEngine", "-emit-module", "-emit-module-path",
                   build / "TailoEngine.swiftmodule", source / "stub/TailoEngine.swift"])
        output_of(["swiftc", "-Onone", "-I", build, "-F", frameworks, "-framework", "TailoEngine", "-Xlinker", "-rpath", "-Xlinker", frameworks,
                   source / "main.swift", "-o", self.program])
        self.about = {k: v for k, v in macos.describe(system).items() if k not in ("os", "machine")}
        self.data = Path(system["data"]).expanduser()

    def command(self, settings: dict, data: Path, on: str) -> tuple[list, dict]:
        (data / "Library/Application Support").mkdir(parents=True)
        # The person's learning file is out of its reach twice over: another home, and no access to the real one.
        fence = f"(version 1)(allow default)(deny file* (subpath {json.dumps(str(self.data), ensure_ascii=False)}))"
        return ["sandbox-exec", "-p", fence, self.program, json.dumps(settings)], {"CFFIXED_USER_HOME": str(data)}


class TaigiHakka:
    PLATFORMS = ("macos",)

    def __init__(self, system: dict) -> None:
        app, build = Path(system["app"]).expanduser(), ROOT / "build/taigihakka"
        self.about = {k: v for k, v in macos.describe(system).items() if k not in ("os", "machine")}
        copy, source = build / app.name, ENGINES / "taigihakka"
        shutil.rmtree(copy, ignore_errors=True)
        shutil.copytree(app, copy, symlinks=True)
        # Signed again, because the maker's signature lets no other library in. The installed app stays as it is.
        output_of(["codesign", "--force", "--sign", "-", copy])
        self.launch, self.library = build / "launch", build / "taigihakka-engine.dylib"
        output_of(["clang", "-O1", source / "launch.c", "-o", self.launch])
        output_of(["clang", "-O1", "-Wall", "-fobjc-arc", "-dynamiclib", "-framework", "Cocoa", "-framework", "InputMethodKit",
                   source / "main.m", "-o", self.library])
        self.program, self.preferences = copy / "Contents/MacOS" / system["process"], system["preferences"]

    def command(self, settings: dict, data: Path, on: str) -> tuple[list, dict]:
        (data / "Library/Application Support").mkdir(parents=True)
        (data / "Library/Preferences").mkdir()
        if settings:
            (data / "Library/Preferences" / f"{self.preferences}.plist").write_bytes(plistlib.dumps(settings))
        # It finds its files through HOME. Were that to fail, it still could not write to the person's own, nor look for updates.
        # The preferences service writes for it, outside its sandbox, so that is out of reach as well.
        library = json.dumps(str(Path.home() / "Library"), ensure_ascii=False)
        fence = f"(version 1)(allow default)(deny network*)(deny file-write* (subpath {library}))"
        fence += '(deny user-preference-write)(deny mach-lookup (global-name "com.apple.cfprefsd.agent") (global-name "com.apple.cfprefsd.daemon"))'
        return ["sandbox-exec", "-p", fence, self.launch, self.library, self.program], {"HOME": str(data), "CFFIXED_USER_HOME": str(data)}


KINDS = {"taigikeyboard": TaigiKeyboard, "taiwanesetaigi": TaiwaneseTaigi, "taigihakka": TaigiHakka}


class Process:
    """One running engine with nothing learned."""

    def __init__(self, engine, settings: dict, on: str) -> None:
        self.folder = tempfile.TemporaryDirectory()
        command, extra = engine.command(settings, Path(self.folder.name), on)
        self.errors = tempfile.TemporaryFile()  # noqa: SIM115
        self.process = subprocess.Popen([str(c) for c in command], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.errors,
                                        text=True, env=os.environ | extra)
        try:
            self.ready = self.answer()
        except BaseException:
            self.close()
            raise

    def answer(self) -> dict:
        for line in self.process.stdout:
            if line.startswith("{"):  # TailoEngine prints lines of its own
                return json.loads(line)
        self.errors.seek(0)
        raise macos.RunError(f"the engine ended: {self.errors.read()[-600:].decode(errors='replace')}")

    def type(self, typed: str) -> dict:
        self.process.stdin.write(typed + "\n")
        self.process.stdin.flush()
        return self.answer()

    def close(self) -> None:
        with contextlib.suppress(OSError):
            self.process.stdin.close()
        self.process.wait(timeout=10)
        self.process.stdout.close()
        self.errors.close()
        self.folder.cleanup()


def lines(row: dict, *, toned: bool, by_word: bool, separator: str = "") -> list[str]:
    """The keys between one confirming and the next."""
    return [keys.typed(words, toned=toned, separator=separator) for words in ([[w] for w in row["words"]] if by_word else [row["words"]])]


def joined(words: list[str]) -> str:
    """Words confirmed one by one, with the space that a person types between two romanized ones."""
    out = ""
    for word in (w.strip() for w in words):
        out += (" " if out and word and not re.search(r"[\u3400-\u9fff\U00020000-\U0003ffff-]$", out) and unicodedata.name(word[0], "").startswith("LATIN") else "") + word
    return out


def measure(engine, system: dict, rows: list[dict], form: str, *, toned: bool, by_word: bool = False) -> list[dict]:
    def sentence(typed: list[str], on: str) -> dict:
        with contextlib.closing(Process(engine, system["forms"][form], on)) as process:
            got = [process.type(line) for line in typed]
        return {"output": joined([g["output"] for g in got]) if by_word else got[0]["output"], "left": "".join(g["left"] for g in got),
                "shown": " ".join(g["shown"] for g in got), "presses": sum(g["presses"] for g in got), "key_us": [t for g in got for t in g["key_us"]]}

    separator = system.get("separators", {}).get(form + ("-toned" if toned else ""), "")

    def one(row: dict) -> dict:
        typed = lines(row, toned=toned, by_word=by_word, separator=separator)
        got = {on: sentence(typed, on) for on in engine.PLATFORMS}
        first = got[engine.PLATFORMS[0]]
        ms = round(sum(first["key_us"]) / 1000, 3)
        seen = [{k: v for k, v in g.items() if k != "key_us"} for g in got.values()]
        if any(s != seen[0] for s in seen):
            raise macos.RunError(f"{row['id']}: the platforms differ: {got}")
        return {"id": row["id"], "keys": " ".join(typed), "ms": ms} | seen[0]

    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(one, rows))


def starting(engine, system: dict, form: str, typed: str) -> float:
    """From starting the process to its first converted word, in ms. All of them start inside a sandbox, which takes time too."""
    class Fenced:
        def command(self, *given) -> tuple[list, dict]:
            command, extra = engine.command(*given)
            return command if command[0] == "sandbox-exec" else ["sandbox-exec", "-p", "(version 1)(allow default)", *command], extra

    start = time.monotonic()
    with contextlib.closing(Process(Fenced(), system["forms"][form], engine.PLATFORMS[0])) as process:
        process.type(typed)
        return (time.monotonic() - start) * 1000


def performance(engine, system: dict, rows: list[dict], form: str) -> dict:
    """One process types the whole set, as in a long session, some times, one after the other. An input method that only
    converts words gets them one by one: a whole sentence would never make it convert."""
    by_word = system.get("converts") == "word"
    typed = [lines(row, toned=False, by_word=by_word) for row in rows]
    first = lines(rows[0], toned=False, by_word=True)[0]
    starts = [starting(engine, system, form, first) for _ in range(START_RUNS + 1)][1:]  # the first one fills the disk cache
    keys_ms, memory, cpu, peaks = [], [], [], []
    for _ in range(RESOURCE_RUNS):
        with contextlib.closing(Process(engine, system["forms"][form], engine.PLATFORMS[0])) as process:
            pid = process.process.pid
            before = usage.of(pid)
            seen, held = [], [before["memory_mb"]]
            for sentence in typed:
                seen += [[t / 1000 for t in process.type(line)["key_us"]] for line in sentence]
                held.append(usage.of(pid)["memory_mb"])
            after = usage.of(pid)
        keys_ms += seen
        memory.append(held)
        cpu.append((after["cpu_ms"] - before["cpu_ms"]) / sum(map(len, seen)))
        peaks.append(after["peak_memory_mb"])
    every = sorted(t for line in keys_ms for t in line)
    places = [[line[n] for line in keys_ms if len(line) > n] for n in range(max(map(len, keys_ms)))]
    return {"by_word": by_word, "runs": RESOURCE_RUNS, "keys": len(every), "start_runs": START_RUNS,
            "start_ms": round(statistics.median(starts), 1), "cpu_ms_per_key": round(statistics.median(cpu), 3), "memory_peak_mb": round(statistics.median(peaks), 3),
            "key_ms": {"p50": round(every[len(every) // 2], 3), "p95": round(every[int(len(every) * 0.95)], 3), "p99": round(every[int(len(every) * 0.99)], 3), "worst": round(every[-1], 3)},
            # The nth key of a line, while a third of the lines are that long.
            "key_ms_by_place": [round(statistics.median(p), 3) for p in places if 3 * len(p) >= len(keys_ms)],
            "memory_mb_by_sentence": [round(statistics.median(m), 3) for m in zip(*memory, strict=True)],
            "installed_mb": round(sum(f.stat().st_size for f in Path(system["app"]).expanduser().rglob("*") if f.is_file() and not f.is_symlink()) / 1e6, 1)}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("system", type=Path)
    p.add_argument("--form", choices=("TL", "HAN", "HL"), nargs="+")
    p.add_argument("--toned", action="store_true")
    p.add_argument("--by-word", action="store_true", help="confirm after every word instead of once per sentence")
    p.add_argument("--performance", action="store_true", help="time, memory and size instead of what is written")
    p.add_argument("--set", type=Path, default=ROOT / "sets/c2")
    p.add_argument("--out", type=Path, help="default: results/<name of the set>")
    a = p.parse_args()
    if not a.form and not a.performance:
        p.error("--form or --performance is needed")
    system = json.loads(a.system.read_text(encoding="utf-8"))
    if missing := set(a.form or ()) - set(system["forms"]):
        p.error(f"{system['name']} has no {', '.join(sorted(missing))} output")
    engine = KINDS[system["engine"]](system)
    about = {"program_sha256": hashlib.sha256(engine.program.read_bytes()).hexdigest(), "os": f"macOS {platform.mac_ver()[0]}",
             "machine": platform.machine()} | engine.about
    home = (a.out or ROOT / "results" / a.set.name) / "engine" / a.system.stem
    if a.performance:
        path = home / "performance.json"
        if path.exists():
            raise macos.RunError(f"already there, never overwritten: {path}")
        found = {"name": system["name"], "form": "HAN"} | performance(engine, system, run.sentences(a.set, "HAN"), "HAN") | run.set_version(a.set) | about
        home.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(found, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(json.dumps({k: v for k, v in found.items() if isinstance(v, float)}, indent=1))
    for form in a.form or ():
        folder = home / (form + ("-toned" if a.toned else "") + ("-word" if a.by_word else ""))
        if folder.exists():
            print(f"already there, never overwritten: {folder}")
            continue
        started = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        done = measure(engine, system, run.sentences(a.set, form), form, toned=a.toned, by_word=a.by_word)
        # Whole sentences are rarely entries of a word list, so there the letters that were typed may be all there is.
        found_words = a.by_word or system.get("converts") != "word"
        if found_words and (lacks := run.wrong_scripts("".join(d["output"] for d in done), form)).startswith("no "):
            raise macos.RunError(f"the {form} output has {lacks}")
        run.save(folder, done, {"name": system["name"], "platform": "engine", "form": form, "toned": a.toned, "confirm_by": "word" if a.by_word else system["confirm_by"],
                                "control": False, "settings": system["forms"][form], "confirm": system["confirm"],
                                "learned_data": "a new process and an empty folder for every sentence", "started": started}
                 | run.set_version(a.set) | about)


if __name__ == "__main__":
    try:
        main()
    except macos.RunError as e:
        raise SystemExit(f"stopped: {e}") from None
