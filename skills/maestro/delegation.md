# Maestro — delegating the work

Read this only after Phase 1 in `SKILL.md` has settled on delegating.

**Don't do the workers' reading for them.** Until they report, read only what you need to split the work: the request, its documents, file names and sizes, and searches that show which file each subtask lives in. Finding the cause and the fix is the worker's job.

## Phase 1 (continued) — Plan the split

The planning runs on the best model at maximum effort — unless the split is obvious:

1. **Obvious split (≤3 subtasks, no shared interfaces to pin): skip the planner.** Write the dispatch prompts yourself per Phase 3, then continue at step 4. Spinning the planner for a trivial decomposition wastes its cost. Pick the between-wave check commands (Phase 3) yourself too.
2. Otherwise spawn `maestro-planner` (fable, xhigh effort, read-only) and wait for its plan before dispatching any worker (see "Waiting on agents" below). Give it: the user's task, all clarification answers, and everything you already learned about the code — paths, conventions, key excerpts. Never make the planner re-discover what you know. It returns the subtask table, open questions, waves, tiers, interface pins, between-wave checks, ONE shared context brief, and a per-subtask dispatch prompt.
3. **Settle the planner's open questions before any worker starts.** Drop any that the code or earlier answers already settle, then ask the rest with the Phase 0 rules (rounds of up to 4, recommended option first). If the user already told you to decide, use the planner's defaults and note them in the final summary. When an answer differs from the default, update every affected prompt, pin and owned-file list yourself; re-run the planner with the answers only if the split itself changes.
4. Verify each dispatch prompt has all six contract parts (Phase 3) and that no two same-wave subtasks own the same file. Fix gaps yourself before dispatching.
5. **Get a go-ahead for expensive plans.** If the plan has more than 4 subtasks or any Heavy worker, show the subtask table (subtask, tier, wave, owned files) and ask one AskUserQuestion: go ahead (recommended), change the plan, or do it inline without subagents. Skip this if the user already told you to proceed without asking.
6. Assemble each worker's final prompt as: shared brief + that subtask's dispatch prompt. Dispatch each wave's agents in parallel — one message, multiple Agent tool calls. Start the next wave only after this one passes its checks (Phase 3).

**Waiting on agents.** Agents may run in the background and notify you when they finish. After dispatching, end your turn if nothing else is left to do; continue when the planner, or every worker in the wave, has reported. Never poll, never predict a pending agent's result, and never edit files an in-flight worker owns.

## Phase 2 — Tier each subtask

The planner assigns tiers; this rubric is the spec it follows and your checklist when reviewing its plan. Match each subtask to the cheapest tier that can do it well:

| Tier | subagent_type | Use for |
|---|---|---|
| Light | `maestro-light` | boilerplate, renames, config, docs, mechanical edits, simple lookups |
| Standard | `maestro-worker` | typical feature/bugfix subtasks, tests, straightforward integrations |
| Heavy | `maestro-heavy` | architecture, tricky algorithms, cross-cutting refactors, gnarly debugging |

Default to Standard when unsure. Never send a Heavy-shaped problem to Light to save cost — a wrong result re-done costs more than the higher tier. Each tier's model and effort are set in its agent file.

## Phase 3 — Dispatch with a mergeability contract

### Baseline — once, before the first worker

- In a git repo, record `git rev-parse HEAD` and `git status --short`. Uncommitted changes are the user's: never stash, reset, discard, or commit them. Outside git, or for owned files that already have uncommitted changes, copy the existing owned files to a temp directory instead.
- Run the full build/test suite once and record which checks already fail. If there is no suite, or it can't run, note that and say so in the final summary.

### Worker contract

The planner drafts every dispatch prompt; you check each against this list before sending. Every assembled worker prompt MUST contain all six parts. Results that can't be merged are wasted spend.

1. **Shared context brief** — written ONCE per wave (by the planner or you), prepended to every worker prompt at dispatch time: overall goal, stack, project conventions, key paths. Workers start cold; if you don't say it, they don't know it.
2. **Context pack** — the files this worker needs, each with one line on why it matters. Point to files and documents; don't paste or retell what the worker can read there, and don't open a file just to describe it.
3. **Exclusive file ownership** — the exact files/directories this agent may create or modify. No two in-flight agents ever own the same file.
4. **Output contract** — the exact deliverables (files to write). The closing report format is built into the worker agents; don't restate it.
5. **Interface pins** — when subtask A's output is consumed by subtask B, YOU define the interface (function signature, type, schema, route, filename) and state it verbatim in both prompts.
6. **Tool guidance** — the NARROW verification command for this subtask only (one test file, a typecheck of owned files), plus any relevant tools. Workers never run the full build/test suite — only you do, at baseline and at merge.

### Isolation

Workers share the working tree by default. Use `isolation: "worktree"` on the Agent call when parallel workers would disturb each other even with separate files — for example, each needs to run a build, or a refactor leaves the tree broken for a while. A worktree needs git and may not contain uncommitted work, so use it only when everything the worker needs, including earlier waves' output, is committed. Never commit just to make that true. Bring each worktree's changes back yourself before running the wave's checks.

### Checks — after every wave

Just before dispatching a wave, `touch` a marker file in a temp directory.

1. **Status** — every worker reported `Status: done`. Resolve any other status first (see below).
2. **Ownership** — run `git stash list` and `git log -1` to confirm no worker changed the repo's state, then list what really changed: `find . -newer <marker> -type f` (skip `.git`, dependencies and build output), plus `git status --short` for deletions. For worktrees, check each one's own diff. Compare the list with the wave's owned files. For a change nobody owns, find out where it came from before acting: keep it if it's needed, undo it only if a worker clearly made it, and never undo what could be the user's own edit.

Before dispatching another wave, also check:

3. **Pins** — every interface pin the next wave consumes exists exactly as pinned.
4. **Quick check** — typecheck, compile, or the tests for the files just changed; not the full suite.

Fix what fails before moving on; never build on a broken wave.

### When a worker doesn't finish

Treat a missing or incomplete report (for example, the worker hit `maxTurns`) as `partial`, and inspect its owned files before doing anything else.

- **Missing information or a file it doesn't own** → supply it or make that change yourself, then retry.
- **Anything else** → retry once with a narrower prompt that includes the error output and what is already done.
- **Retry failed** → move up one tier, once. If that fails, or it was already Heavy, do it inline. If the blocker is a decision only the user can make, ask.

Never retry with an unchanged prompt.

## Phase 4 — Merge + verify

1. Read each worker's report and `git diff --stat`, then review by risk. **Never print the whole diff** (a bare `git diff`, or one over the whole source folder). Pick the files first, then run `git diff -- <those files>`:
   - **Read the diff** for Heavy subtasks, shared or widely used code, security or data handling, anything listed under "Assumptions made", and changes bigger than the subtask suggests.
   - **For the rest**, check one file per worker, and read more of that worker's files only if it shows a problem. Say in the final summary which files you didn't review.
   - Let the test run in step 3 judge the workers' new tests; open them only if one fails or a subtask has none.
2. Integrate the seams yourself: imports, wiring, anything reported as "left for integration".
3. Run the real check — the FULL build/test suite (workers only ran their narrow checks) — and compare it with the baseline: new failures are yours to fix; report pre-existing ones, don't fix them unless asked. A worker saying "done and tested" is a claim, not evidence.
4. Failures or conflicts: small → fix inline; substantial → follow "When a worker doesn't finish" in Phase 3. After any fix, re-run the checks it affects, and finish on a full-suite run with no new failures. If you can't get there, tell the user exactly what still fails.
5. Final summary to the user: what was done, how it was split, which tiers ran on what (usage transparency), any defaults you picked instead of asking, any failures that predate the work, and anything left unfinished.
