#!/usr/bin/env python3
"""Record a finished skill and/or Rattle-native tool into rattle-library.

Usage:
  python3 scripts/record.py skill <skill-dir> [--replace]
  python3 scripts/record.py tool  <tool-dir>  [--replace]
  python3 scripts/record.py --all <manifest.json>

What it does
  skill: validates <skill-dir> with skills/skillsmith/scripts/check-skill.sh, then copies the
         folder to skills/<name>/ (refuses to overwrite an existing entry unless --replace).
  tool:  validates the Rattle tool folder (<name>.rattle, <name>_test.rt, <name>.meta), then
         copies ONLY the source files to tools/<name>/ — built binaries (*.bin) and launchers
         are never committed.
  always: regenerates INDEX.md with scripts/build_index.py.

Exit codes: 0 ok, 1 validation failed, 2 usage / missing input, 3 entry already exists.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHECK_SKILL = ROOT / "skills" / "skillsmith" / "scripts" / "check-skill.sh"
TOOL_SUFFIXES = (".rattle", "_test.rt", ".meta")


def die(msg, code=2):
    print(f"[ERROR] {msg}", file=sys.stderr)
    sys.exit(code)


def run_index():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "build_index.py")])
    if r.returncode != 0:
        die("build_index.py failed", 1)


def record_skill(src, replace=False):
    src = Path(src).resolve()
    if not (src / "SKILL.md").is_file():
        die(f"no SKILL.md in {src}")
    name = src.name
    r = subprocess.run(["bash", str(CHECK_SKILL), str(src)], capture_output=True, text=True)
    sys.stdout.write(r.stdout)
    if r.returncode != 0:
        sys.stderr.write(r.stderr)
        die(f"skill check failed for {src}")
    dst = ROOT / "skills" / name
    if dst.exists():
        if not replace:
            die(f"skills/{name} already exists (use --replace to update it)", 3)
        shutil.rmtree(dst)

    def skip(_dir, names):
        # never commit built Rattle binaries or launchers that wrap them
        out = []
        for n in names:
            q = Path(_dir) / n
            if q.suffix == ".bin" or (q.is_file() and q.suffix == "" and os.access(q, os.X_OK)):
                out.append(n)
        return out

    shutil.copytree(src, dst, ignore=skip)
    print(f"recorded skill skills/{name} ({sum(1 for _ in dst.rglob('*') if _.is_file())} files, binaries excluded)")
    return name


def record_tool(src, replace=False):
    src = Path(src).resolve()
    if not src.is_dir():
        die(f"tool dir not found: {src}")
    rattle = sorted(src.glob("*.rattle"))
    if len(rattle) != 1:
        die(f"expected exactly one .rattle in {src}, found {len(rattle)}")
    name = rattle[0].stem
    meta = src / f"{name}.meta"
    test = src / f"{name}_test.rt"
    missing = [p.name for p in (meta, test) if not p.is_file()]
    if missing:
        die(f"tool {name} is incomplete: missing {', '.join(missing)}")
    mtext = meta.read_text(encoding="utf-8", errors="replace")
    for key in ("name=", "description=", "usage="):
        if f"\n{key}" not in "\n" + mtext:
            die(f"{meta.name} has no {key.rstrip('=')} line")
    if "luajit" in rattle[0].read_text(encoding="utf-8", errors="replace"):
        die(f"{rattle[0].name} mentions luajit — Rattle-native tools only")
    dst = ROOT / "tools" / name
    if dst.exists():
        if not replace:
            die(f"tools/{name} already exists (use --replace to update it)", 3)
        shutil.rmtree(dst)
    dst.mkdir(parents=True)
    kept = []
    for f in (rattle[0], test, meta):
        shutil.copy2(f, dst / f.name)
        kept.append(f.name)
    print(f"recorded tool tools/{name} ({', '.join(kept)}; binaries not committed)")
    return name


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0 if args else 2
    replace = "--replace" in args
    args = [a for a in args if a != "--replace"]
    kind = args[0]
    if kind == "skill" and len(args) == 2:
        record_skill(args[1], replace)
    elif kind == "tool" and len(args) == 2:
        record_tool(args[1], replace)
    else:
        die(__doc__.strip().splitlines()[2])
    run_index()
    return 0


if __name__ == "__main__":
    sys.exit(main())
