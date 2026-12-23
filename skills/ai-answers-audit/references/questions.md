# Building the question set

The question set decides everything after it. Testing keywords the brand ranks for, or questions that name the brand, produces a visibility score that measures nothing.

## Where buyer words come from

1. Sales call notes, demo forms, support tickets, "how did you hear about us" answers.
2. Reddit, Hacker News and forum threads. Search `site:reddit.com <category> recommend` and copy how people phrase the question.
3. Review sites: what reviewers say they were trying to do before they bought.
4. Competitors' alternatives and vs pages.

## The mix (for 24 discovery questions)

| Type | Count | Example |
|---|---|---|
| best / category, in category words | 3 | "best form builder for a local service business" |
| best / category, in buyer words | 3 | "what should i use so clients can book and pay on my site" |
| persona, size, budget, country or use case | 4 | "booking forms for a 6 chair salon that takes deposits" |
| alternatives to a competitor | 4 | "alternatives to Paperlane" |
| competitor vs competitor | 3 | "Paperlane vs Inkpost for a salon" |
| price or value | 3 | "cheapest booking form tool with deposits" |
| problem or how-to | 4 | "how do i stop no-shows without taking cards over the phone" |

Keep the same proportions for a different total. At least 1 of each type. About half of the discovery questions in buyer words. In buyer-word questions, leave out the category's product words: not "best appointment scheduling SaaS" but "clients keep forgetting their appointment and i lose the slot".

For a local business, every question carries the city.

## Tags

```markdown
| id | prompt | type | words | buyer | stage |
|---|---|---|---|---|---|
| p01 | best form builder for a local service business | best | category | owner | ready |
| p02 | what should i use so clients can book and pay on my site | best | buyer | owner | ready |
| p03 | alternatives to Paperlane | alternatives | buyer | owner | ready |
```

`type` is best, persona, alternatives, vs, price or howto. `words` is category or buyer. `buyer` is a short audience tag. `stage` is research or ready.

## Branded questions (not scored)

Add 5 or 6, ids b01 onward, type `branded`:

- "what is <brand>"
- "how much does <brand> cost"
- "does <brand> support <a feature they have>"
- "<brand> vs <main competitor>"
- "is <brand> good for <their main use case>"

If the name is easy to confuse, include the domain: "what is Protegee Studio (protegee.studio)".

## Rules

- Never name the brand in a discovery question.
- Write like a person types: short, sometimes lowercase, sometimes with context.
- One question per prompt.
- Do not write "this app" or "my project". Agents then search the disk.
- Ready-to-buy questions (alternatives, vs, price) weigh more in the fix list.

## Bad and good

| Bad | Why | Good |
|---|---|---|
| "Northbeam Forms reviews" | names the brand | "is it worth paying for booking software or should we keep the paper diary" |
| "forms" | a keyword, not a question | "best booking form for a salon that takes deposits" |
| "top 10 appointment scheduling platforms for enterprises in 2026" | nobody types this | "a booking page that works on instagram for a small clinic" |
