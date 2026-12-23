# Writing the fixes

Draft into `aeo/fixes/`, one file per fix. Each file starts with the action, the evidence row, the questions it should move, and where it goes.

## Page types

**A page for one exact buyer question.** Title is the question in the buyer's words. The first two sentences answer it. Then who it is for, how it works, limits, prices, a short example.

**"<Brand> vs <Competitor>".** One per real competitor that wins answers. Same criteria for both, real numbers, a section on where the competitor is better.

**"Alternatives to <Competitor>" and "Alternatives to <Brand>".**

**Use-case and persona pages.** One per persona or industry where the brand lost.

**Original data.** Suggest the cheapest original data the brand could publish. Never invent the numbers.

**Pricing page.** Every price, limit and plan as text.

**Docs and changelog.** Dated, current, copyable.

## Edits to existing pages

- Pages AI cites without recommending the brand: add who it is for, a clear answer, prices, a comparison.
- Outdated prices, features or plan names: fix them. Change the "last updated" date only if the content really changed.
- Dead pages AI still cites: redirect each to the closest live page.
- Unknown URLs that return the homepage: return 404.

## Emails and posts (drafts only)

- Correction request: what is wrong, the correct fact, a proof link. Under 100 words.
- List inclusion request: why the brand fits the list's criteria. Under 100 words. Most will be ignored or ask for payment.
- Reddit or forum reply: only where the brand genuinely answers the question, affiliation stated. Never pretend, never use fake accounts.
- Profile updates: the exact text to paste so the one-line description matches everywhere.

## Review checklist

- Every fact is true and checked against the live site or the user.
- No invented numbers, customers, quotes or results.
- The first two sentences answer the question.
- Competitors are described fairly, with a source for any claim about them.
- Prices and limits are text.
- One question or one comparison, not everything.

## Shipping

If the site's code is in the working directory and the user says yes, edit on a new branch and show the diff. Do not merge, deploy, publish, post or send. Note shipped dates in `aeo/fixes/shipped.md`.
