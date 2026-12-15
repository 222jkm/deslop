# Deslop

A skill for Claude Code and Codex. It removes empty language and needless design elements while it preserves facts, meaning, and the author’s voice.

## Install with your agent

Paste this into Claude Code or a local Codex chat:

```text
Install the deslop skill from https://github.com/222jkm/deslop.
Read the README and follow the install steps for this app.
Keep any existing installation. Verify the installed files and tell me how to use the skill.
```

### Steps for the installing agent

1. Use the path for the app that is running:

   | App | Personal install folder | Use |
   | --- | --- | --- |
   | Claude Code | `~/.claude/skills/deslop` | `/deslop` |
   | Codex | `~/.agents/skills/deslop` | `Use $deslop` |

2. Check if that folder exists. If it does, report its path and state. Do not replace it.
3. Create the parent folder and clone `https://github.com/222jkm/deslop.git` into the install folder. Keep the full folder, including `SKILL.md`, `agents/`, `scripts/`, and `tests/`.
4. Verify that `SKILL.md` has `name: deslop`. Read it and check that its scan script exists. Python 3 is needed only for the optional scan and tests.
5. Check that the app lists the skill. If it has not loaded, ask the user to start a new session. Report file checks separately from confirmed app loading.

These steps install the skill on the machine where the agent runs. The agent needs file and network access. A remote session does not install files on the user’s computer.

## Install from a terminal

Git is required. Use the commands for your app. These commands are for macOS or Linux.

### Claude Code

```sh
mkdir -p ~/.claude/skills
git clone https://github.com/222jkm/deslop.git ~/.claude/skills/deslop
```

Then use:

```text
/deslop revise this document. Keep its facts and citations.
```

### Codex

```sh
mkdir -p ~/.agents/skills
git clone https://github.com/222jkm/deslop.git ~/.agents/skills/deslop
```

Then use:

```text
Use $deslop to revise this document. Keep its facts and citations.
```

For an audit, ask the skill to report changes. For an edit, ask it to change the file. Start a new session if the skill does not appear.

## Update

Paste this into the agent where you installed the skill:

```text
Update my installed deslop skill from https://github.com/222jkm/deslop.
Find the existing installation and preserve any local changes.
Pull the latest main branch with git pull --ff-only.
Verify that the installed commit matches origin/main.
Tell me if I need to start a new session to load the update.
```

For an unchanged Git installation, the agent can run `git pull --ff-only` from the installed skill folder. If local changes or a different install method prevent the update, it must report the issue before replacing files. Start a new session to use the updated instructions.

## Optional text scan

From the installed skill folder:

```sh
python3 scripts/scan.py document.md --json
```

The scanner reads UTF-8 Markdown or plain text. It reports phrases for review and does not change the file. It excludes Markdown code fences and inline code. Review each match in context. Exit code 0 means the scan completed. Exit code 2 means an input error occurred.

## Tests

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```
