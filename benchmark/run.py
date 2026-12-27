"""Run tasks with and without Maestro. python run.py OUT_DIR task:model[:repeat] ...

Each pair runs both versions at the same time in fresh project copies. A pair starts only if
its worst case still fits under the total cap, so half-finished comparisons are avoided.
"""
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import large_tasks
import tasks

TOTAL_CAP, RUN_CAP, TIMEOUT, PARALLEL_PAIRS = 8.6, 5.0, 40 * 60, 1  # US dollars per OUT_DIR and per run; raise the first for a full round
MAESTRO = Path(__file__).resolve().parent.parent / ".claude"
MODELS = {"opus": "claude-opus-5-6", "sonnet": "claude-sonnet-5-6"}
lock = threading.Lock()
reserved = 0.0


def git(root, *args):
    return subprocess.run(["git", "-c", "user.name=bench", "-c", "user.email=bench@example.invalid", "-c", "core.autocrlf=false", *args], cwd=root, capture_output=True, text=True, check=True).stdout


def spent(out):
    return sum(json.loads(p.read_text(encoding="utf-8"))["cost"] for p in out.glob("*/result.json"))


def run_one(out, task, model, arm, repeat=1):
    folder = out / f"{task}-{model}-{arm}-{repeat}"
    folder.mkdir(parents=True)
    project = folder / "shopkit"
    large = task == "issues"
    large_tasks.build(project) if large else tasks.build(task, project)
    if arm != "plain":
        for part in ("skills", "agents"):
            shutil.copytree(MAESTRO / part, project / ".claude" / part)
    (project / ".gitignore").write_text("__pycache__/\n.claude/\n", encoding="utf-8")
    git(project, "init", "-q")
    git(project, "add", "-A")
    git(project, "commit", "-qm", "Start")
    prompt = ("/maestro " if arm != "plain" else "") + (large_tasks.PROMPT if large else tasks.PROMPTS[task])
    if arm == "delegate":  # not Maestro's own choice: shows what delegation costs and gains
        prompt += " Delegate the fixes to Maestro's subagents instead of doing them inline."
    command = [shutil.which("claude"), "-p", "--model", MODELS[model], "--output-format", "stream-json", "--verbose",
               "--setting-sources", "project", "--strict-mcp-config", "--permission-mode", "auto", "--max-budget-usd", str(RUN_CAP)]
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "CLAUDE_EFFORT")}
    began, timed_out = time.time(), False
    with open(folder / "stream.jsonl", "wb") as stream, open(folder / "stderr.txt", "wb") as errors:
        process = subprocess.Popen(command, cwd=project, stdin=subprocess.PIPE, stdout=stream, stderr=errors, env=env)
        try:
            process.communicate(prompt.encode(), timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            timed_out = True
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)] if os.name == "nt" else ["kill", str(process.pid)], capture_output=True)
            process.wait()
    wall = time.time() - began
    result = {"task": task, "model": model, "arm": arm, "repeat": repeat, "wall_seconds": round(wall, 1), "timed_out": timed_out, **summarise(folder / "stream.jsonl")}
    if result["cost"] is None:
        result["cost"], result["cost_unknown"] = RUN_CAP, True  # count the worst case
    git(project, "add", "-A")
    result["diff"] = git(project, "diff", "--cached", "--shortstat").strip()
    (folder / "result.json").write_text(json.dumps(result, indent=1), encoding="utf-8")  # the cost must count even if scoring fails
    result.update(large_tasks.score(project) if large else tasks.score(task, project))
    if large:
        result["label"] = large_tasks.LABEL
    (folder / "result.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("task", "model", "arm", "wall_seconds", "cost", "ending", "passed", "hidden", "regressions", "own_suite_ok", "agents", "denied")}), flush=True)


def summarise(path):
    events = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    start = next((e for e in events if e.get("type") == "system" and e.get("subtype") == "init"), {})
    finals = [e for e in events if e.get("type") == "result"]
    final = finals[-1] if finals else {}
    agents, tools = [], {}
    for event in events:
        if event.get("type") == "assistant":
            for block in event["message"].get("content", []):
                if block.get("type") == "tool_use":
                    tools[block["name"]] = tools.get(block["name"], 0) + 1
                    if block["name"] in ("Agent", "Task"):
                        agents.append(block["input"].get("subagent_type"))
    return {
        "cost": max((e["total_cost_usd"] for e in finals), default=None),
        "ending": final.get("subtype"),
        "result_events": len(finals),
        "models": final.get("modelUsage", {}),
        "turns": sum(e.get("num_turns", 0) for e in finals),
        "agents": agents,
        "tools": tools,
        "denied": sum(len(e.get("permission_denials", [])) for e in finals),
        "maestro_loaded": "maestro" in start.get("skills", []),
        "plugins": [p.get("name") for p in start.get("plugins", [])],
        "final_message": final.get("result", ""),
    }


def run_pair(out, task, model, repeat=1):
    global reserved
    with lock:
        if spent(out) + reserved + 2 * RUN_CAP > TOTAL_CAP:
            print(f"SKIPPED {task}:{model}, not enough budget left", flush=True)
            return
        reserved += 2 * RUN_CAP
    try:
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(lambda arm: run_one(out, task, model, arm, int(repeat)), ("plain", "maestro")))
    finally:
        with lock:
            reserved -= 2 * RUN_CAP


if __name__ == "__main__":
    out = Path(sys.argv[1]).resolve()
    if sys.argv[2:3] == ["--one"]:
        task, model, arm, repeat = sys.argv[3].split(":")
        assert spent(out) + RUN_CAP <= TOTAL_CAP, "not enough budget left"
        run_one(out, task, model, arm, int(repeat))
        sys.exit()
    with ThreadPoolExecutor(PARALLEL_PAIRS) as pool:
        for future in [pool.submit(run_pair, out, *item.split(":")) for item in sys.argv[2:]]:
            future.result()
    print(f"total spent ${spent(out):.2f}")
