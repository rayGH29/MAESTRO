# Maestro benchmark

Runs the same task in Claude Code with and without Maestro, and compares cost, time, tokens and quality.

## Round 1: small project

16 runs on a 1,000-line project: 4 tasks, 2 lead models, one run per version. Total cost $5.57. Raw rows: `results/runs.json`.

| Lead model | Cost, plain | Cost, Maestro | Hidden tests passed |
|---|---|---|---|
| Opus 5.6 | $1.82 | $1.91 (+4.9%) | all, both versions |
| Sonnet 5.6 | $0.90 | $0.95 (+4.6%) | all, both versions |

Time was within 1% for both models. Maestro never started a subagent, because each task was small enough to do inline. So this round measures the overhead of loading Maestro, **not** what delegation gains or costs. With one run per version, small differences may be chance.

## Round 2: large project

In progress. 20 bugs planted in a renamed copy of a 26,000-line library, each with a report that describes only the symptom.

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
```

The round 2 project is built from your own pip installation: [rich](https://github.com/Textualize/rich) (MIT, Copyright (c) 2020 Will McGugan) and [pygments](https://pygments.org) (BSD). `large_tasks.py` quotes a few lines of `rich`.
