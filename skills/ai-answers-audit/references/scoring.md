# Scoring

## Three different things

| Term | Meaning |
|---|---|
| Mention | the answer names the brand |
| Recommendation | the answer presents the brand as a good choice for this buyer |
| Citation | the answer links to the brand's own site as a source |

The script can find a name. It cannot tell a recommendation from a warning. Fill each answer's `recommended` list after the first script run.

- In "alternatives to X" questions, X itself is not recommended, even if named first.
- A brand named only in a caveat, a "but avoid", or a list of what exists without a verdict is mentioned, not recommended.
- If the answer says "it depends" and gives picks per situation, every pick counts, in the order given.

## Position

The brand's position is its place in the `recommended` list: "2nd of 5". Report position, not just presence.

## Numbers to report

Use discovery questions only.

- **Recommended rate:** answers recommending the brand / all answers.
- **Mention rate:** answers naming the brand / all answers.
- **Citation rate:** answers citing the brand's own domain / all answers.
- **First place:** answers where the brand is the first recommended.
- **Share of voice:** the brand's recommendations / all recommendations in the filled lists.

Split each by engine, by `type`, by `words`, and by `buyer` or `stage` when those tags exist.

Compare the recommended rate on category-word questions with buyer-word questions. If the brand wins one and vanishes on the other, that gap is usually a finding.

## Why you lost each question

For every discovery question where the brand was not recommended, give exactly one label.

| Label | What the answer shows | Usual fix |
|---|---|---|
| Open ground | recommends no vendor at all | publish the clearest answer to that exact question |
| Not in the running | does not name or cite the brand | get onto the pages it cites, or build the page type it cites |
| Cited, not picked | cites the brand's site, recommends others | fix the cited page: who it is for, pricing, a comparison, proof |
| Named, not picked | names the brand but recommends others | find the reason it gives and answer it on the site and in third-party sources |
| Wrong facts | describes the brand incorrectly | fix the source page it cites |

## Also flag

- Untracked competitors recommended in 2 or more answers.
- Questions where no vendor was recommended.
- Searched vs from memory: cited links usually mean the engine searched. Pages and lists change searched answers faster than answers from memory.
- Cited but not recommended: open the cited page. It is being used as a source and is missing the thing that would make the engine pick the brand.

## Honesty

- With one run per question, say "one sample per question" next to every number.
- Do not compare two runs collected differently.
- A brand that appears in 3 of 40 answers is not "losing". Say what the answers show.
