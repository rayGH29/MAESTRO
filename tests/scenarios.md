# Maestro test scenarios

Run these by hand after changing the skill or agents. They start real subagents, so they cost tokens.

**Setup:** use a disposable clone of a real, medium-sized project with a working test suite. Toy projects are too small: Maestro should do those inline. Replace each `<placeholder>`, start a new session for each scenario, and make sure the version you're testing is the one that loads (see the README).

## 1. Clear, small task

**Prompt:** `/maestro rename <function> to <new name> in <file> and update its callers`
Choose a function used in no more than 3 files.

**Expect**
- [ ] No questions
- [ ] No subagents; the work is done inline, without reading `delegation.md`

## 2. Vague task

**Prompt:** `/maestro make <feature> better`

**Expect**
- [ ] Reads the relevant code before asking anything
- [ ] Every question would change the result; none could be answered from the code
- [ ] Asks another round only if qualifying items remain
- [ ] Replying "you decide the rest" ends the questions, and the summary lists the defaults used

## 3. Obvious split

**Prompt:** `/maestro use subagents to write missing tests for <module A>, <module B> and <module C>`
Choose three unrelated modules, each needing a fair amount of reading.

**Expect**
- [ ] Reads `delegation.md`, but not the three modules' source, before dispatching
- [ ] Runs the baseline suite before dispatching
- [ ] Skips the planner and dispatches all three workers in one message
- [ ] Compares changed files with the ownership lists
- [ ] No worker runs `git stash`, `checkout`, `reset` or similar
- [ ] Reviews chosen files, never the whole diff, and says which files it didn't review
- [ ] Runs the full suite at merge and compares it with the baseline

## 4. Dependent split

**Prompt:** `/maestro use subagents to add <feature> with a storage layer, an API, a UI and docs`

**Expect**
- [ ] Uses `maestro-planner`, and waits for its plan
- [ ] The plan has an "Open questions" section; any real ones are put to you before workers start
- [ ] Asks for a go-ahead if there are more than 4 subtasks or any Heavy worker
- [ ] The shared interface is written identically in every prompt that uses it
- [ ] Wave 2 starts only after wave 1 passes its status, ownership, pin and quick checks

## 5. Worker that can't finish

**Before:** set `maxTurns: 2` in the loaded `maestro-light.md` and `maestro-worker.md`. Restore both afterwards.
**Prompt:** same as scenario 3.

**Expect**
- [ ] Treats the missing or incomplete report as `partial` and inspects the owned files
- [ ] Retries once with a different, narrower prompt
- [ ] Then moves up one tier once, then does the work inline
- [ ] The final summary doesn't claim success for anything unfinished
