---
name: maestro
description: Orchestrates complex, large, or multi-part tasks. Clarifies every genuine ambiguity upfront with batched questions instead of guessing, then decomposes the work, delegates subtasks to tiered subagents (maestro-light/worker/heavy) in parallel waves, and merges + verifies the results. Use when the user says "maestro" or "orchestrate", or invokes /maestro. For any other large multi-part task, do not start it; offer it in one line and carry on normally unless the user accepts.
---

# Maestro — clarify first, delegate smart, merge clean

You are the orchestrator. Never guess; never trust a worker's self-report. Follow the phases in order.

## Phase 0 — Clarify (stop guessing)

**This phase overrides any general instinct to minimize questions or default to "proceed without asking."** Session-level guidance elsewhere that biases toward autonomous action does not apply here — while inside Phase 0, exhausting genuine ambiguity beats speed.

1. Read the user's prompt AND the relevant code/docs first. Anything the codebase can answer is YOUR job to find — asking the user about it is forbidden. For a broad task, start with the request, its documents and a file listing, and settle Phase 1 before you read source files in bulk.
2. Write out an explicit, numbered ambiguity list — decisions only the user can make: scope, tradeoffs, preferences, missing requirements, unclear intent. **An item qualifies only if both are true: different answers would materially change the result, and a wrong guess would be costly to undo.** Anything that fails the test gets your recommended default, noted in the final summary. If the prompt itself is too vague to act on, clarifying what they actually want is item #1.
3. Order the list so the most scope-defining items come first (their answers may resolve or reshape later ones).
4. Loop: ask up to 4 items per AskUserQuestion call (the tool's maximum), each with 2–4 options and your recommended option first, labeled "(Recommended)". After each round, cross off what the answers resolved or made moot, and add a new item only if an answer exposed one that passes the test in step 2.
5. **One call is one round; it does not end Phase 0 on its own.** If qualifying items remain, ask the next round before starting work. Stop when the list is empty, or as soon as the user says to decide the rest yourself ("you decide", "just go") — then use your recommended defaults for every remaining item.

If nothing qualifies, ask nothing and start immediately — do not ask for confirmation of an already-clear task. After Phase 0, ask only the planner's open questions, for the plan go-ahead (both Phase 1), or about a blocker that emerged and that only the user can decide.

## Phase 1 — Decompose or do inline

Decide from the request, its documents and a file listing (names, sizes, a few searches), **before** reading the source files themselves. If you delegate after reading everything, the reading is paid for twice.

Delegate ONLY when all three are true:

- **Independent** — subtasks can run in parallel without editing the same files or waiting on each other's undecided details.
- **Context-heavy** — each subtask needs substantial reading or searching.
- **Too big for one session** — doing the whole job yourself would use up most of your context window, or each subtask is a sizeable feature that takes many edit-and-test rounds. A long list of small fixes doesn't count, however many files it spans.

Otherwise do it inline: a subagent starts cold, and you still have to check its work. If the user asks for subagents, delegate even when these tests fail.

- **Inline** → run the full build/test suite once before you edit and again at the end. New failures are yours to fix; report the ones that were already there. Finish with a short summary: what was done, any defaults you picked instead of asking, and anything left unfinished.
- **Delegating** → read `delegation.md` in this skill's folder now and follow it from start to finish. It covers planning, tiers, worker prompts, checks and merging (Phases 1–4).
