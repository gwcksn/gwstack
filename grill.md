# Grill: how to ask the user questions

Used by the brainstorm and by the plan step. Interview the user until you both mean the same thing. Based on `grilling` from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT, Copyright (c) 2026 Matt Pocock).

## Facts and decisions
- **Facts are your job.** Anything the code, the config, a command or the docs can answer, look up before you ask, reading only the parts you need. Never ask the user for it, and never leave it as "not checked".
- **Decisions are the user's.** Put each one to them and wait. Never answer your own question, and never pick silently: a choice you noticed is a question.

## Rounds
See the work as a tree: each decision opens the decisions that hang off it.
1. Find every decision that can be asked now, because nothing it depends on is still open. Ask all of those in one round. There is no fixed number.
2. A question that depends on another one still open waits for a later round.
3. Wait for the answers. Then work out the tree again: what did they settle, open or change? Ask the next round. If an answer conflicts with an earlier one or with the code, say so and ask that again.
4. Done when no branch is open and nothing is silently assumed.

Look in every branch that fits the task: is it needed at all, who uses it, what is in and out, data and where it lives, what the user sees (also empty, loading and error), wrong input and edge cases, who may do it, what happens to existing data and behaviour, how they will know it works. Skip what is already answered. A small task may need one round or none; don't invent questions to fill one.

## Format
Send the round as a normal message, not with a question tool, which limits how many you can ask:

```
❓ **Q1 - <title>**: <the question in plain words, with options a, b, c when there is a real choice>

➡️ <your recommended answer, and why in a few words>

---

❓ **Q2 - <title>**: ...
```

- Keep counting across rounds (round 2 starts after the last number), so an answer like "4 yes, 5 b" is always clear.
- Word each question so that "yes" accepts your recommendation. "Yes to all" accepts the whole round.
- An unanswered question stays open: ask it again in the next round.

## When the user steers
- "Enough", "wrap up" or "you decide": stop asking. Take your recommendation for what is still open and list those as assumptions where they can see them, in the idea summary or the plan.
- "I don't know": explain the options in one or two lines and recommend one. If it can only be answered by seeing it (look, feel), say so, propose the simplest version to try, and move on.
- The rounds keep growing: the scope is too big. Propose splitting it, and grill only the first piece.

## The end
No open questions is not a yes. The user must still confirm: the idea summary in a brainstorm, the plan approval in the plan step. Nothing is built before that.
