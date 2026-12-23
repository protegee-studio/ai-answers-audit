# AI answers audit

A free skill your coding agent runs. It asks the questions buyers ask ChatGPT, Claude, Gemini, Perplexity, Google AI Mode and Copilot, scores who gets named, cited and recommended, finds wrong facts, checks whether AI can read the site, and writes a ranked fix list.

No API keys. No dashboard. MIT licensed.

This is one careful pass on one day. It does not run on a schedule, keep history, or publish fixes.

## What it does

| Step | What happens |
|---|---|
| Questions | Builds 20 to 25 buyer questions that never name the brand, plus branded questions kept out of the score. Half use category words, half use buyer words. |
| Answers | Collects answers from a clean state: a temporary or incognito chat, one question per chat. Writes a paste pack for engines the agent cannot open itself. |
| Score | Separates named, cited and recommended. Records position, share of voice, and why each lost question was lost. |
| Accuracy | Checks what AI says about prices, plans and features against the live site. |
| Competitors | Opens the pages AI cites, and the lists, threads and videos that name rivals and not the brand. |
| Site | Checks AI crawler access, JavaScript-only pages, prices as text, schema, canonicals, llms.txt, sitemap dates, and dead URLs that still return 200. |
| Fixes | A ranked list where every action points to evidence, then drafts the user asked for. |

## Install

### Claude Code

```
/plugin marketplace add protegee-studio/ai-answers-audit
/plugin install ai-answers-audit@protegee
```

Then ask: "run an AI answers audit for example.com".

From a terminal:

```bash
claude plugin marketplace add protegee-studio/ai-answers-audit
claude plugin install ai-answers-audit@protegee
```

### Cursor

```bash
git clone https://github.com/protegee-studio/ai-answers-audit.git
mkdir -p ~/.cursor/skills
cp -R ai-answers-audit/skills/ai-answers-audit ~/.cursor/skills/
```

Or copy the same folder to `.cursor/skills/ai-answers-audit` in one project.

### Any other agent

Point the agent at `skills/ai-answers-audit/SKILL.md` and ask it to follow that file.

The helper scripts need Python 3 and nothing else. Their tests:

```bash
python3 -I skills/ai-answers-audit/scripts/tests/test_scripts.py
```

## What it does not do

It does not promise a rank. One answer is a sample. Collecting two engines by hand takes about an hour. If an engine cannot be asked in a clean state, the report says so and leaves that engine out of the score.
