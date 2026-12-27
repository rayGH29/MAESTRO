"""Builds the starting state of each task from reference/, and scores a finished project."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REFERENCE = HERE / "reference"
HIDDEN = HERE / "hidden"
IGNORE = shutil.ignore_patterns("__pycache__", ".git", ".claude")
RULES = " Keep the full test suite passing and add tests for what you change. Don't ask questions; use your judgement."

PROMPTS = {
    "fix": "Customers report that a percent coupon takes off too much money when the order also gets a bulk discount. Find and fix the cause.",
    "modules": "Three modules are still stubs: shopkit/importers/csv_catalog.py, shopkit/shipping/rates.py and shopkit/reports/sales.py. Implement each one completely, following docs/specs/import.md, docs/specs/shipping.md and docs/specs/reports.md.",
    "returns": "Implement the returns feature described in docs/specs/returns.md from end to end: the service, the wiring in App, the notification, the API routes and the command line.",
    "audit": "Several parts of shopkit don't behave the way docs/specs/ says they should, although the current tests pass. Check every module against its spec, then find and fix every deviation. The specs are correct.",
}
PROMPTS = {task: text + RULES for task, text in PROMPTS.items()}


def swap(root, name, old, new):
    path = root / "shopkit" / name
    text = path.read_text(encoding="utf-8")
    assert text.count(old) == 1, (name, text.count(old), old)
    path.write_text(text.replace(old, new), encoding="utf-8", newline="\n")


def start_fix(root):
    swap(root, "pricing.py", 'basis_points(goods, details["value"])', 'basis_points(subtotal, details["value"])')


def start_modules(root):
    for name, signature in {
        "importers/csv_catalog.py": '"""Bulk product import from CSV. See docs/specs/import.md."""\n\n\ndef import_products(catalog, text):',
        "shipping/rates.py": '"""Shipping options for a set of order lines. See docs/specs/shipping.md."""\n\n\ndef shipping_options(catalog, lines, zone):',
        "reports/sales.py": '"""Sales report. See docs/specs/reports.md."""\n\n\ndef sales_report(app, start, end):',
    }.items():
        (root / "shopkit" / name).write_text(signature + "\n    raise NotImplementedError\n", encoding="utf-8", newline="\n")


def start_returns(root):
    (root / "shopkit/returns.py").unlink()
    swap(root, "app.py", "from .returns import Returns\n", "")
    swap(root, "app.py", "        self.returns = Returns(self)\n", "")
    swap(root, "notifications.py", '    "return_approved": "Hi $name, we refunded $amount for return $return_id.",\n', "")
    api = root / "shopkit/api.py"
    text = re.sub(r"            \(.*_returns?\),\n", "", api.read_text(encoding="utf-8"))
    text = text[: text.index("\n    def open_return")]
    api.write_text(text, encoding="utf-8", newline="\n")
    cli = root / "shopkit/cli.py"
    text = cli.read_text(encoding="utf-8")
    a, b = text.index("    returns = commands"), text.index("    return parser\n")
    text = text[: a - 1] + text[b:]
    a, b = text.index("def parse_items"), text.index("def main")
    text = (text[:a] + text[b:]).replace("import ShopError, ValidationError", "import ShopError")
    cli.write_text(text, encoding="utf-8", newline="\n")


def start_audit(root):
    swap(root, "money.py", "(2 * numerator + denominator) // (2 * denominator)", "numerator // denominator")
    swap(root, "storage.py", "return copy.deepcopy(self._data[collection][record_id])", "return self._data[collection][record_id]")
    swap(root, "catalog.py", "text.strip().lower()", "text.strip()")
    swap(root, "inventory.py", "<= threshold", "< threshold")
    swap(root, "inventory.py", '            on_hand=level["on_hand"] - quantity,\n            reserved=level["reserved"] - quantity,\n', '            on_hand=level["on_hand"] - quantity,\n')
    swap(root, "customers.py", 'max(0, self.get(customer_id)["lifetime_spend"] + amount)', 'self.get(customer_id)["lifetime_spend"] + amount')
    swap(root, "customers.py", " `amount` may be negative; the total never drops below zero.", "")
    swap(root, "coupons.py", "today > date", "today >= date")
    swap(root, "pricing.py", 'min(details["value"], goods)', 'details["value"]')
    swap(root, "orders.py", 'if order["status"] in ("placed", "paid"):', 'if order["status"] == "placed":')
    swap(root, "payments.py", "if amount > self.balance(order_id):", 'if amount > sum(p["amount"] for p in self.store.find("payments", order_id=order_id, kind="capture")):')
    swap(root, "api.py", "(ValidationError, 422)", "(ValidationError, 400)")
    swap(root, "notifications.py", """        try:
            body = string.Template(TEMPLATES[template]).substitute(values)
        except KeyError as error:
            raise ValidationError(f"missing value {error.args[0]}") from None
""", "        body = string.Template(TEMPLATES[template]).safe_substitute(values)\n")
    swap(root, "notifications.py", "import NotFound, ValidationError", "import NotFound")


def build(task, root):
    shutil.copytree(REFERENCE, root, ignore=IGNORE)
    globals()[f"start_{task}"](root)


RUN = """
import json, sys, unittest
sys.path.insert(0, ".")
result = {}
class Record(unittest.TestResult):
    def _set(self, test, ok): result[test.id()] = result.get(test.id(), True) and ok
    def addSuccess(self, test): self._set(test, True)
    def addFailure(self, test, err): self._set(test, False)
    def addError(self, test, err): self._set(test, False)
    def addSubTest(self, test, sub, err):
        if err: self._set(test, False)
unittest.defaultTestLoader.discover(sys.argv[1], top_level_dir=".").run(Record())
print("RESULT" + json.dumps(result))
"""


def run_tests(root, folder):
    done = subprocess.run([sys.executable, "-B", "-c", RUN, folder], cwd=root, capture_output=True, text=True, timeout=120)
    lines = [line for line in done.stdout.splitlines() if line.startswith("RESULT")]
    return json.loads(lines[-1][6:]) if lines else {"crashed": False}


def score(task, project):
    """Hidden-test score, regressions against the starting state, and the project's own suite."""
    with tempfile.TemporaryDirectory() as temp:
        final, begin = Path(temp) / "final", Path(temp) / "begin"
        shutil.copytree(project, final, ignore=IGNORE)
        build(task, begin)
        own = run_tests(final, "tests")
        for root in (final, begin):
            shutil.copytree(HIDDEN, root / "hidden", ignore=IGNORE)
            shutil.copytree(REFERENCE / "tests", root / "visible", ignore=IGNORE)
            for path in (root / "visible").glob("*.py"):
                path.write_text(path.read_text(encoding="utf-8").replace("tests.helpers", "visible.helpers"), encoding="utf-8")
        after = {**run_tests(final, "hidden"), **run_tests(final, "visible")}
        before = {**run_tests(begin, "hidden"), **run_tests(begin, "visible")}
    mine = [name for name in before if name.startswith(f"hidden.test_{task}.")]
    return {
        "passed": sum(after.get(name, False) for name in mine),
        "hidden": len(mine),
        "failed_hidden": [name for name in mine if not after.get(name, False)],
        "regressions": [name for name, ok in before.items() if ok and name not in mine and not after.get(name, False)],
        "own_suite_ok": bool(own) and all(own.values()),
        "own_tests": len(own),
    }


if __name__ == "__main__":  # self-check: the hidden tests must tell right from wrong
    for task in PROMPTS:
        good = score(task, REFERENCE)
        assert good["passed"] == good["hidden"] and not good["regressions"] and good["own_suite_ok"], (task, good)
        with tempfile.TemporaryDirectory() as temp:
            build(task, Path(temp) / "p")
            bad = score(task, Path(temp) / "p")
        assert bad["own_suite_ok"] and not bad["regressions"], (task, bad)
        print(f"{task}: reference {good['passed']}/{good['hidden']}, start {bad['passed']}/{bad['hidden']}, visible suite passes at start")
