#!/usr/bin/env python3
"""Verify every record in rattle-library.

  skills/<name>/  -> bash skills/skillsmith/scripts/check-skill.sh must pass and name == folder
  tools/<name>/   -> <name>.rattle, <name>_test.rt, <name>.meta present, meta has name/description/
                     usage/version, source is pure Rattle (no Lua shebang, no luajit), no *.bin
  INDEX.md        -> must equal what scripts/build_index.py generates

Exit 0 iff every entry passes. With --build-tools (needs the Rattle toolchain and
rattle_toolsmith) each tool is also compiled and its native test run.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHECK_SKILL = ROOT / "skills" / "skillsmith" / "scripts" / "check-skill.sh"
TOOLSMITH = Path("/srv/rattle-toolsmith/rattle_toolsmith")


def main():
    build = "--build-tools" in sys.argv[1:]
    fails = 0
    total = 0
    sk = ROOT / "skills"
    for d in sorted(p for p in sk.iterdir() if p.is_dir()):
        total += 1
        r = subprocess.run(["bash", str(CHECK_SKILL), str(d)], capture_output=True, text=True)
        ok = r.returncode == 0 and d.name == next(
            (l.split(":", 1)[1].strip() for l in (d / "SKILL.md").read_text().splitlines() if l.startswith("name:")), "")
        print(("ok   " if ok else "FAIL ") + f"skill {d.name}" + ("" if ok else "\n" + r.stdout))
        if not ok:
            fails += 1
    tl = ROOT / "tools"
    for d in sorted(p for p in tl.iterdir() if p.is_dir()):
        total += 1
        name = d.name
        problems = []
        src = d / f"{name}.rattle"
        test = d / f"{name}_test.rt"
        meta = d / f"{name}.meta"
        for p in (src, test, meta):
            if not p.is_file():
                problems.append(f"missing {p.name}")
        if list(d.glob("*.bin")):
            problems.append("committed binary (.bin)")
        if src.is_file():
            text = src.read_text(encoding="utf-8", errors="replace")
            if text.startswith("#!") or "luajit" in text:
                problems.append("not pure Rattle (shebang/luajit)")
        if meta.is_file():
            mt = "\n" + meta.read_text(encoding="utf-8", errors="replace")
            for key in ("\nname=", "\ndescription=", "\nusage=", "\nversion="):
                if key not in mt:
                    problems.append(f"meta lacks {key.strip('=')}")
            if f"\nname={name}\n" not in mt:
                problems.append("meta name != folder")
        if build and not problems and TOOLSMITH.is_file():
            with tempfile.TemporaryDirectory() as t:
                for f in (src, test, meta):
                    (Path(t) / f.name).write_bytes(f.read_bytes())
                r = subprocess.run([str(TOOLSMITH), "tool", "check", str(Path(t) / src.name)],
                                   capture_output=True, text=True)
                if r.returncode != 0:
                    problems.append("tool check failed:\n" + r.stdout + r.stderr)
        ok = not problems
        print(("ok   " if ok else "FAIL ") + f"tool {name}" + ("" if ok else " — " + "; ".join(problems)))
        if not ok:
            fails += 1
    cur = (ROOT / "INDEX.md").read_text(encoding="utf-8") if (ROOT / "INDEX.md").is_file() else ""
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build_index.py")], capture_output=True)
    new = (ROOT / "INDEX.md").read_text(encoding="utf-8")
    total += 1
    ok = cur == new
    print(("ok   " if ok else "FAIL ") + "INDEX.md up to date")
    if not ok:
        fails += 1
    print(f"---\n{total - fails} ok, {fails} failed")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
