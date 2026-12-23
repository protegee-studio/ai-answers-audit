# Devtools: can coding agents use the product?

## 1. Do agents recommend it?

Add 3 to 5 howto questions a developer would give a coding agent. Never write "this app". Run them through Claude from an empty folder and note which product it picks.

## 2. Can an agent install it from the docs alone?

Ask the user first. This installs the product in a throwaway folder.

1. Make an empty temp folder.
2. In a fresh subagent, give only: "Using only <docs URL>, set up <product> in a new <language> project and <do the smallest real task>. Do not use any other knowledge of <product>. Report every step that failed and why."
3. Record whether it finished, where it got stuck, and how many attempts it took.

Never use production keys. Use a test key the user gives, or stop at auth and report how far it got.

## 3. What do agents write from memory?

Ask a fresh subagent with no web access to write the smallest real task with the product. Compare with current docs: package name, imports, methods, API version, auth. Whatever it gets wrong is what agents learned from old pages.

## 4. Are the docs' code examples current?

Check the package version in the docs against the registry. Flag old major versions and deprecated methods.

## 5. Are the docs agent-readable?

- `/llms.txt` that lists the docs pages, and Markdown versions of docs pages.
- Auth and setup as text with copyable commands.
- One quickstart that works top to bottom.
- An install prompt people can paste into their agent.
- For a remote connector: the public connect page names the server address, and the well-known OAuth documents load.

## 6. Other agents, fix and retest

Put the install task in `aeo/agents/other-agents.md` for Cursor, Codex or Copilot. After a docs fix ships, run the same task again.

## Report

A table: task, finished, where it failed, the doc page, the fix. Then package, docs version, latest version.
