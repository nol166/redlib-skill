---
description: Set the redlib instance URL the redlib skill uses
argument-hint: "<instance URL>"
disable-model-invocation: true
---

Set the redlib instance for the redlib skill.

URL given: `$ARGUMENTS`

If no URL was given above, run
`python3 "${CLAUDE_PLUGIN_ROOT}/skills/redlib/redlib.py" config` to show the
current one, then ask the user to paste their instance URL and stop until they
do.

With a URL, run this, passing the URL as one quoted argument exactly as the
user gave it:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/redlib/redlib.py" config "<URL>"
```

The script checks that the instance answers like redlib, then saves it to
`~/.config/redlib/url`. Report its output as given. If it refuses the
instance, say why and offer `--no-check`, which saves it unchecked; do not add
that flag unless the user asks. Do not edit the config file any other way.
