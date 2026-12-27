"""Turn run folders into the results page's data file. python export.py OUT.json ROUND=RUNS_DIR ..."""
import json
import sys
from pathlib import Path

TASKS = {"fix": "Small fix", "modules": "Three modules", "returns": "Returns feature", "audit": "Find 12 bugs"}
VERSIONS = {"plain": "Plain", "maestro": "Maestro", "delegate": "Maestro, told to delegate"}
AFTER = "Maestro, delegating after fixes"  # round 3 reran the delegated runs with the changed skill
rows = []
for item in sys.argv[2:]:
    number, folder = item.split("=", 1)
    for path in sorted(Path(folder).glob("*/result.json")):
        r = json.loads(path.read_text(encoding="utf-8"))
        total = lambda key: sum(m[key] for m in r["models"].values())
        rows.append({
            "run": f"r{number}-{r['task']}-{r['model']}-{r['arm']}" + (f"-{r['repeat']}" if r.get("repeat") else ""),
            "round": int(number),
            "task": TASKS.get(r["task"], r.get("label", r["task"])),
            "model": r["model"].capitalize(),
            "version": AFTER if number == "3" else VERSIONS[r["arm"]],
            "passed": r["passed"], "hidden_tests": r["hidden"], "broken": len(r["regressions"]),
            "seconds": r["wall_seconds"], "cost_usd": round(r["cost"], 4),
            "new_input_tokens": total("inputTokens") + total("cacheCreationInputTokens"),
            "cached_input_tokens": total("cacheReadInputTokens"),
            "output_tokens": total("outputTokens"),
            "total_tokens": sum(total(k) for k in ("inputTokens", "cacheCreationInputTokens", "cacheReadInputTokens", "outputTokens")),
            "subagents": len(r["agents"]),
        })
order = {name: n for n, name in enumerate(TASKS.values())}
rows.sort(key=lambda r: (r["round"], order.get(r["task"], 99), r["model"], [*VERSIONS.values(), AFTER].index(r["version"])))
meta = [{"label": "export.py", "value": Path(__file__).read_text(encoding="utf-8"), "type": "code", "lang": "python"},
        {"label": "Input", "value": "result.json of each benchmark run, reported by Claude Code"}]
Path(sys.argv[1]).write_text(json.dumps({"rows": rows, "meta": meta}, indent=1), encoding="utf-8")
print(len(rows), "rows")
