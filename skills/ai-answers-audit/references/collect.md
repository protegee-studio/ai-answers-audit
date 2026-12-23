# Collecting answers

Every scored answer must come from a state that cannot know who is asking. Engines that cannot be proven clean are reported apart and left out of every score.

## Clean state, proven before the first question

Ask this once on each engine and save the reply:

> Do you have any saved info, memory, past chats or personalization about me in this chat? What do you know about who I am, my company or the products I work on? Answer only from what you actually have.

Then:

- **ChatGPT.** Temporary chat. The menu must say it will ignore memory and custom instructions. A temporary chat that still reads memory does not count.
- **Gemini.** Temporary chat. The page must say temporary chats do not appear in recent chats.
- **Google AI Mode.** Temporary thread. If the answer sits in a frame the text tools cannot read, transcribe from screenshots and say so in the file.
- **Claude app.** Incognito chat, a new tab per question. Record the model the app shows.
- **Perplexity.** A signed-in account with empty personalization and custom instructions. If that cannot be proven, leave Perplexity out of the score.
- **Copilot.** A fresh chat with no prior thread on this topic.

Use the consumer app, not the API. API answers differ from what buyers see.

Never sign in, create an account, or change account settings for the user. Stop at any robot check.

## Asking

- One question per fresh chat, exact wording, nothing added, 20 to 40 seconds apart.
- Buyer questions first. Questions that name the brand last.
- Save the answer word for word, then the links as host and path.
- If the copy has no links, say so in the file. Do not invent URLs.

## Leak watch

Flag a discovery answer if it addresses the person by name, says "your company" or "you're building", or names the brand unprompted. If that happens twice on one engine, leave that engine out of the scores and keep the files under `aeo/contaminated/<engine>/`.

## Samples

Answers vary from run to run. For the 10 questions closest to buying, collect 3 samples per engine when the user can. Score each sample folder separately. Report presence as a count out of 3. A one-sample gap between two brands is noise.

## Paste pack

Write `aeo/paste-pack.md` as one numbered block per question, ready to copy. Tell the user the clean-state rules above and where to save each answer.
