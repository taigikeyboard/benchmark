"""Types a set into an input method's own engine, with no window or permission; and measures what the engine uses.

  uv run python runner/engine.py systems/<name>.json --form HAN HL TL [--toned] [--set sets/c1] [--out results]
  uv run python runner/engine.py systems/<name>.json --resources

Every scored sentence gets a new process and an empty data folder. Writes the same files as run.py, in
<out>/engine/<system>/<form>[-toned]/, or resources.json beside them.

`"engine": "taigikeyboard"`: built from the checkout in build/taigikeyboard, at the system file's `commit`:
  git clone https://github.com/taigikeyboard/taigikeyboard build/taigikeyboard && git -C build/taigikeyboard checkout <commit>
Its core is shared by macOS, Windows and Linux: each sentence is typed as all three, and a set on which they differ is refused.
`"engine": "taiwanesetaigi"`: the framework inside the installed app.
"""

import argparse
import contextlib
import hashlib
import json
import os
import platform
import statistics
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import keys
import macos
import run
import usage

ROOT = Path(__file__).resolve().parents[1]
ENGINES = Path(__file__).resolve().parent / "engines"
RESOURCE_RUNS = 5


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


KINDS = {"taigikeyboard": TaigiKeyboard, "taiwanesetaigi": TaiwaneseTaigi}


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


def measure(engine, system: dict, rows: list[dict], form: str, *, toned: bool) -> list[dict]:
    def sentence(typed: str, on: str) -> dict:
        with contextlib.closing(Process(engine, system["forms"][form], on)) as process:
            return process.type(typed)

    def one(row: dict) -> dict:
        typed = keys.typed(row["words"], toned=toned)
        got = {on: sentence(typed, on) for on in engine.PLATFORMS}
        first = got[engine.PLATFORMS[0]]
        ms = round(sum(first["key_us"]) / 1000, 3)
        seen = [{k: v for k, v in g.items() if k != "key_us"} for g in got.values()]
        if any(s != seen[0] for s in seen):
            raise macos.RunError(f"{row['id']}: the platforms differ: {got}")
        return {"id": row["id"], "keys": typed, "ms": ms} | seen[0]

    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(one, rows))


def resources(engine, system: dict, rows: list[dict], form: str) -> dict:
    """One process types the whole set, as in a long session; the median of some runs, one after the other."""
    typed = [keys.typed(row["words"], toned=False) for row in rows]
    runs = []
    for _ in range(RESOURCE_RUNS):
        start = time.monotonic()
        with contextlib.closing(Process(engine, system["forms"][form], engine.PLATFORMS[0])) as process:
            ready, pid = (time.monotonic() - start) * 1000, process.process.pid
            before = usage.of(pid)
            times = sorted(t for line in typed for t in process.type(line)["key_us"])
            after = usage.of(pid)
        runs.append({"start_ms": ready, "start_cpu_ms": before["cpu_ms"], "memory_ready_mb": before["memory_mb"],
                     "memory_after_mb": after["memory_mb"], "memory_peak_mb": after["peak_memory_mb"],
                     "cpu_ms_per_key": (after["cpu_ms"] - before["cpu_ms"]) / len(times), "key_ms_median": times[len(times) // 2] / 1000,
                     "key_ms_p95": times[int(len(times) * 0.95)] / 1000, "key_ms_worst": times[-1] / 1000})
    return {"runs": len(runs), "keys": len(times)} | {k: round(statistics.median(r[k] for r in runs), 3) for k in runs[0]}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("system", type=Path)
    p.add_argument("--form", choices=("TL", "HAN", "HL"), nargs="+")
    p.add_argument("--toned", action="store_true")
    p.add_argument("--resources", action="store_true", help="memory, CPU and time per key instead of what is written")
    p.add_argument("--set", type=Path, default=ROOT / "sets/c1")
    p.add_argument("--out", type=Path, default=ROOT / "results")
    a = p.parse_args()
    if not a.form and not a.resources:
        p.error("--form or --resources is needed")
    system = json.loads(a.system.read_text(encoding="utf-8"))
    if missing := set(a.form or ()) - set(system["forms"]):
        p.error(f"{system['name']} has no {', '.join(sorted(missing))} output")
    rows = [json.loads(line) for line in (a.set / "rows.jsonl").read_text(encoding="utf-8").splitlines()]
    engine = KINDS[system["engine"]](system)
    about = {"program_sha256": hashlib.sha256(engine.program.read_bytes()).hexdigest(), "os": f"macOS {platform.mac_ver()[0]}",
             "machine": platform.machine()} | engine.about
    home = a.out / "engine" / a.system.stem
    if a.resources:
        path = home / "resources.json"
        if path.exists():
            raise macos.RunError(f"already there, never overwritten: {path}")
        found = {"name": system["name"], "form": "HAN"} | resources(engine, system, rows, "HAN") | run.set_version(a.set) | about
        home.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(found, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(json.dumps({k: v for k, v in found.items() if isinstance(v, float)}, indent=1))
    for form in a.form or ():
        folder = home / (form + ("-toned" if a.toned else ""))
        if folder.exists():
            print(f"already there, never overwritten: {folder}")
            continue
        started = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        done = measure(engine, system, rows, form, toned=a.toned)
        if (lacks := run.wrong_scripts("".join(d["output"] for d in done), form)).startswith("no "):
            raise macos.RunError(f"the {form} output has {lacks}")
        run.save(folder, done, {"name": system["name"], "platform": "engine", "form": form, "toned": a.toned, "confirm_by": system["confirm_by"],
                                "control": False, "settings": system["forms"][form], "confirm": system["confirm"],
                                "learned_data": "a new process and an empty folder for every sentence", "started": started}
                 | run.set_version(a.set) | about)


if __name__ == "__main__":
    try:
        main()
    except macos.RunError as e:
        raise SystemExit(f"stopped: {e}") from None
