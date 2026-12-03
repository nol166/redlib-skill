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

Clone the repo once and symlink it into each agent's skills directory, so
every agent uses the same copy:

```bash
git clone https://github.com/nol166/redlib-skill.git ~/code/redlib-skill
ln -s ~/code/redlib-skill ~/.claude/skills/redlib        # Claude Code
ln -s ~/code/redlib-skill ~/.pi/agent/skills/redlib      # pi
```

Tell it where your instance is, in either of these places (the environment
variable wins):

```bash
mkdir -p ~/.config/redlib
echo 'http://redlib.example.lan:8080' > ~/.config/redlib/url
# or
export REDLIB_URL=http://redlib.example.lan:8080
```

With neither set, it uses `http://localhost:8080`. The file is the more
reliable option: an environment variable set in a shell profile does not
reach agents started from a desktop app or some terminal multiplexers.

## Use it directly

```bash
python3 redlib.py search "unified memory bandwidth" -r LocalLLaMA --sort top -t week
python3 redlib.py feed LocalLLaMA --sort new -n 20
python3 redlib.py post https://www.reddit.com/r/LocalLLaMA/comments/<id>/<slug>/
```

Add `--json` to any subcommand for machine-readable output.

## Public instances

It works with a public instance as long as that instance lets scripts in.
Pick one from the [instance list](https://github.com/redlib-org/redlib-instances)
and set its `https://` URL as above. On 2026-12-03, of nine listed instances:

- 3 served feeds, search and posts;
- 2 served feeds, but Reddit refused their search and post requests;
- 4 sat behind a bot check (Anubis, go-away or Cloudflare) that blocks every
  scripted client, this one included;
- 1 did not answer.

The script says which case you hit instead of printing "no results". A
working public instance can stop working at any time when Reddit
rate-limits it, so hosting your own is the reliable option. redlib is a
single container.

Please go easy on volunteer-run instances: this tool makes one request per
command, so the load comes from how often your agent calls it.

## Why curl and not urllib

On macOS, Local Network privacy can block a Homebrew (ad-hoc-signed) Python
from reaching LAN hosts, even with Python allowed, and a Python upgrade can
break it again. The system `curl` is Apple-signed and is not affected.

## License

MIT
