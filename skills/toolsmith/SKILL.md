---
name: toolsmith
description: Use when you need to make, check, promote or call Rattle-native tools (compiled Rattle binaries, no Lua), or turn a finished job's work record into a complete skill with its matched tools using rattle_toolsmith.
---

# Rattle toolsmith and skillsmith

`rattle_toolsmith` (0.3.0) is one CLI that makes tools native to Rattle and turns finished work into full skills.
No LuaJIT, no hlcheck on the tool path. Needs the prebuilt Rattle toolchain at `/opt/rattleup/toolchain/root`.

## Make and call a tool on the fly

```sh
rattle_toolsmith tool new wordcount --description "counts words" --usage "wordcount TEXT" --arg "text text yes Text to count"
rattle_toolsmith tool check .tools/wordcount.rattle       # compiles with rattle + runs the native test
wordcount "a b c"                                           # launcher runs the compiled .bin (~25 ms build)
```

`tool new` writes `NAME.rattle` (Rust-dialect Rattle: `pub fn run(args: &Vec<String>) -> Option<String>`),
`NAME_test.rt`, `NAME.meta`, a launcher `NAME` and compiles `NAME.bin` at once. `--body-file` injects real logic.

## Promote into the shared set

```sh
LC_TOOLS_SHARED=/path/shared rattle_toolsmith tool promote wordcount
rattle_toolsmith tool call --dir .tools wordcount "a b c"   # validates args vs NAME.meta, then execs the binary
rattle_toolsmith tool index --check
```

`tool call` never uses a shell, PATH or a Lua fallback; a legacy `NAME.lua` is ignored with a clear error.
Promote bumps the patch version, keeps `.bak-<time>` copies, regenerates `INDEX.md` and appends a changelog line.

## Turn finished work into a full skill

Write a work record (markdown: `# Title`, `when:`, `tags:`, `$ command` blocks with the real output,
`## Pitfalls`, `## Verification`, `## Tools`) then:

```sh
rattle_toolsmith skill from-work blood-install --record WORK.md --dir .skills \
  --tool "blood-project-check | checks a Blood package | blood-project-check DIR | arg=dir path yes Project directory"
```

This writes a complete `SKILL.md` (trigger description, When to Use, numbered Procedure from the real commands,
Commands and Real Output, Pitfalls, Verification, References), `references/*.md`, and `tools/` with a Rattle-native
tool per declaration (new -> check -> promote). It validates the skill and exits non-zero if a tool fails.

## Validate

```sh
rattle_toolsmith skill check .skills/NAME      # == skillsmith check-skill.sh
rattle_toolsmith skill list --dir .skills
rattle_harness --skill NAME -p "task" --cwd DIR  # loads <cwd>/.skills/NAME/SKILL.md
```

## Rules

- Never print keys or tokens; never run an unproved tool you did not read.
- One tool, one job. Keep the generated `.rattle` small and pure std unless FFI is truly needed.
- Do not delete or overwrite an existing shared tool without promoting a new name; promote keeps `.bak` copies.
- Tests before done: `tool check` on the tool and `skill check` on the skill must both pass.
