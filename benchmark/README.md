# Maestro benchmark

Runs the same task in Claude Code with and without Maestro, and compares cost, time, tokens and quality.

## Round 1: small project

16 runs on a 1,000-line project: 4 tasks, 2 lead models, one run per version. Total cost $5.57. Raw rows for both rounds: `results/runs.json`.

| Lead model | Cost, plain | Cost, Maestro | Hidden tests passed |
|---|---|---|---|
| Opus 5.6 | $1.82 | $1.91 (+4.9%) | all, both versions |
| Sonnet 5.6 | $0.90 | $0.95 (+4.6%) | all, both versions |

Time was within 1% for both models. Maestro never started a subagent, because each task was small enough to do inline. So this round measures the overhead of loading Maestro, **not** what delegation gains or costs. With one run per version, small differences may be chance.

## Round 2: large project

10 runs on a renamed copy of a 26,000-line library with 20 planted bugs, each with a report that describes only the symptom. Total cost $10.82. Every run fixed all 20 bugs, and none broke the tests that passed at the start.

| Lead model | Version | Runs | Average cost | Average time | Subagents per run |
|---|---|---|---|---|---|
| Opus 5.6 | Plain | 2 | $1.40 | 167 s | 0 |
| Opus 5.6 | Maestro | 2 | $1.46 (+4%) | 193 s (+16%) | 0 |
| Opus 5.6 | Maestro, told to delegate | 1 | $1.68 (+20%) | 225 s (+35%) | 3 |
| Sonnet 5.6 | Plain | 2 | $0.69 | 167 s | 0 |
| Sonnet 5.6 | Maestro | 2 | $0.53 (-23%) | 128 s (-23%) | 0 |
| Sonnet 5.6 | Maestro, told to delegate | 1 | $0.97 (+41%) | 159 s (-4%) | 3 |

Left to decide, Maestro did the work inline, and that was cheaper than delegating it. Sonnet's saving didn't come from subagents and may be chance.

**Limits:** there are only one or two runs per version. 20 small fixes still fit in one session, so this doesn't test large features or long jobs. Each run could see its $5 spending cap, and one Maestro run gave it as a reason not to delegate.

### Delegated runs after fixing the skill

The two delegated runs were repeated after splitting out `delegation.md` and telling the lead to read less before delegating. One run per model, $2.47 in total, 20/20 bugs fixed in both.

| Lead model | Cost, before | Cost, after | Time, before | Time, after |
|---|---|---|---|---|
| Opus 5.6 | $1.68 | $1.42 (-16%) | 225 s | 179 s (-20%) |
| Sonnet 5.6 | $0.97 | $1.06 (+9%) | 159 s | 159 s |

With Opus, delegating now costs about the same as plain Claude Code. With Sonnet it still costs about half as much again.

Rounds 1 and 2 used the skill as of commit `2a23d21`. The stricter review rule and the ban on commands such as `git stash` in workers were added after these reruns and haven't been measured.

## How it works

- Each run is a headless `claude -p` in a fresh copy of the project, with user settings, plugins and MCP servers left out. The Maestro version also gets `.claude/skills` and `.claude/agents` from this repo, and its prompt starts with `/maestro`.
- Quality is scored with hidden tests Claude isn't given, tests that passed before the run, and the project's own suite.

| File | Purpose |
|---|---|
| `tasks.py`, `reference/`, `hidden/` | Round 1 tasks, the correct project and its hidden tests |
| `large_tasks.py`, `large/` | Round 2 project builder, planted bugs and hidden tests |
| `run.py` | Runs the comparisons, with a spending cap |
| `export.py` | Turns run results into rows |

## Run it

Needs Python with a pip that bundles `rich` 14.2.0 (tested with Python 3.14 and pip 26.1.1), git, and Claude Code signed in. **Runs cost real money**; see the caps at the top of `run.py`.

```
python -B tasks.py                               # check round 1 scoring, free
python -B large_tasks.py                         # check round 2 scoring, free
python -B run.py OUT_DIR fix:sonnet issues:opus  # run comparisons
python -B run.py OUT_DIR --one issues:opus:delegate:1  # one run, told to delegate
```

The round 2 project is built from your own pip installation: [rich](https://github.com/Textualize/rich) (MIT, Copyright (c) 2020 Will McGugan) and [pygments](https://pygments.org) (BSD). `large_tasks.py` quotes a few lines of `rich`.
