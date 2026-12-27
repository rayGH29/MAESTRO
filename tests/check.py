"""Check that text repeated across Maestro's files still matches. Run: python tests/check.py"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AGENTS = ROOT / ".claude" / "agents"
SKILL = ROOT / ".claude" / "skills" / "maestro" / "SKILL.md"
DELEGATION = SKILL.with_name("delegation.md")
WORKERS = ["maestro-light", "maestro-worker", "maestro-heavy"]
errors = []


def check(ok, message):
    if not ok:
        errors.append(message)


def load(path):
    """Return (frontmatter dict, body). Handles only the flat `key: value` lines used here."""
    match = re.match(r"---\n(.*?)\n---\n(.*)", path.read_text(encoding="utf-8"), re.S)
    if not match:
        sys.exit(f"FAIL: {path.name} has no frontmatter")
    fields = dict(line.split(": ", 1) for line in match[1].splitlines() if ": " in line)
    return fields, match[2]


def tier_rows(text):
    return re.findall(r"^\| (?:Light|Standard|Heavy) \| `maestro-.*$", text, re.M)


agents = {path.stem: load(path) for path in sorted(AGENTS.glob("maestro-*.md"))}
_, skill = load(SKILL)
delegation = DELEGATION.read_text(encoding="utf-8")
check("`delegation.md`" in skill, "SKILL.md no longer points to delegation.md")
readme = (ROOT / "README.md").read_text(encoding="utf-8")

for name in WORKERS + ["maestro-planner"]:
    if name not in agents:
        sys.exit(f"FAIL: missing agent file {name}.md")

for name, (fields, _) in agents.items():
    for key in ("name", "description", "model", "effort", "maxTurns", "disallowedTools"):
        check(fields.get(key), f"{name}: missing {key}")
    check(fields.get("name") == name, f"{name}: name does not match the filename")
    row = next((l for l in readme.splitlines() if l.startswith("|") and f"{name}.md" in l), "")
    for key in ("model", "effort"):
        check(f"`{fields.get(key)}`" in row, f"README: {key} for {name} is out of date")

for name in WORKERS[1:]:
    check(agents[name][1] == agents[WORKERS[0]][1], f"{name}: instructions differ from {WORKERS[0]}")

check(len(tier_rows(delegation)) == 3, "delegation.md: expected 3 tier rows")
check(tier_rows(delegation) == tier_rows(agents["maestro-planner"][1]), "Tier tables differ: delegation.md vs planner")

for name in set(re.findall(r"`(maestro-[a-z]+)`", skill + delegation)):
    check(name in agents, f"Skill mentions unknown agent {name}")

print("\n".join(f"FAIL: {e}" for e in errors) or "OK: all Maestro files agree")
sys.exit(bool(errors))
