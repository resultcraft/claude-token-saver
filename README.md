# Claude Token Saver

A Claude Code plugin that tracks per-session token usage locally and helps you prepare concise context before using Claude Code's built-in `/compact`.

## Install for local testing

Clone this repository, then start Claude Code with the plugin directory:

```sh
claude --plugin-dir /path/to/claude-token-saver
```

In Claude Code:

- Run `/claude-token-saver:usage` to view the 10 most recently updated sessions.
- Run `/claude-token-saver:save-tokens` to prepare a compact, continuation-ready note. Then run the built-in `/compact` and use the note as its instructions.

## What it tracks

After each assistant response, the Stop hook reads usage metadata from the session transcript and saves aggregate token counts under `~/.claude/token-saver/sessions/`. It records the session ID, update time, and input, output, cache-read, and cache-creation token counts. It does not copy prompts, responses, file contents, or transcript text. No API key is needed.

The report is token volume, not a billing estimate: model prices vary, and the transcript may not include usage metadata in every Claude Code version. Counts are refreshed after responses and reflect the full transcript total, not just the latest response.

## Development

Run the focused tests with:

```sh
python3 -m unittest discover -s tests
```
