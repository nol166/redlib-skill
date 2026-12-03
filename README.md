# redlib skill

An agent skill for searching and reading Reddit through a self-hosted
[redlib](https://github.com/redlib-org/redlib) instance. It works with
[Claude Code](https://docs.claude.com/en/docs/claude-code) and
[pi](https://github.com/badlogic/pi-mono), and with any agent that loads
`SKILL.md` skills.

The agent gets search, subreddit feeds, and posts with their top comments, as
plain text or JSON. The tool is read-only: it sends GET requests only, and a
runtime check refuses any curl flag that would send a body or another method.

## Requirements

- A redlib instance: your own, or a public one (see below)
- Python 3.9+ (stdlib only) and `curl`

## Install

**Claude Code** (as a plugin; the skill shows up as `redlib:redlib`). Inside
Claude Code:

```
/plugin install redlib --marketplace nol166/redlib-skill
```

or from a shell:

```bash
claude plugin marketplace add nol166/redlib-skill
claude plugin install redlib@redlib-skill
```

**pi:**

```bash
pi install git:github.com/nol166/redlib-skill
```

**By hand, or to share one copy between agents:** clone the repo and symlink
the skill folder into each agent's skills directory.

```bash
git clone https://github.com/nol166/redlib-skill.git ~/code/redlib-skill
ln -s ~/code/redlib-skill/skills/redlib ~/.claude/skills/redlib     # Claude Code
ln -s ~/code/redlib-skill/skills/redlib ~/.pi/agent/skills/redlib   # pi
```

## Point it at your instance

In Claude Code or pi, run `/redlib-config` with your instance's URL (or run
it bare and paste the URL when asked):

```
/redlib-config http://redlib.example.lan:8080
```

In Claude Code it may be listed as `/redlib:redlib-config`. It checks that
the URL answers like redlib, then saves it to `~/.config/redlib/url`. Without
an agent, or with a symlinked install, run the script instead:

```bash
python3 skills/redlib/redlib.py config http://redlib.example.lan:8080
python3 skills/redlib/redlib.py config          # show the one in use
```

A URL with no scheme is taken as `https://`; write `http://` for a
plain-HTTP instance. `--no-check` saves a URL without checking it.

`REDLIB_URL`, if set, overrides the file. With neither, it uses
`http://localhost:8080`. The file is the more reliable option: an
environment variable set in a shell profile does not reach agents started
from a desktop app or some terminal multiplexers.

## Use it directly

```bash
python3 skills/redlib/redlib.py search "unified memory bandwidth" -r LocalLLaMA --sort top -t week
python3 skills/redlib/redlib.py feed LocalLLaMA --sort new -n 20
python3 skills/redlib/redlib.py post https://www.reddit.com/r/LocalLLaMA/comments/<id>/<slug>/
```

Add `--json` to any subcommand for machine-readable output.

## Public instances

It works with some of the instances on the
[public instance list](https://github.com/redlib-org/redlib-instances), but
not all. Many sit behind a bot check that blocks scripts, and Reddit
rate-limits others. Your mileage may vary. When an instance fails, the
script says why instead of printing "no results". Hosting your own is the
reliable option; redlib is a single container.

Please go easy on volunteer-run instances.

## Why curl and not urllib

On macOS, Local Network privacy can block a Homebrew (ad-hoc-signed) Python
from reaching LAN hosts, even with Python allowed, and a Python upgrade can
break it again. The system `curl` is Apple-signed and is not affected.

## License

MIT
