"""Round 2: 20 bugs planted in a renamed copy of rich 14.2.0 (MIT), taken from the installed pip."""
import shutil
import tempfile
from pathlib import Path

import pip._vendor.pygments
import pip._vendor.rich

import tasks

HERE = Path(__file__).resolve().parent / "large"
VENDOR = Path(pip._vendor.rich.__file__).parent.parent
LABEL = "Fix 20 issues, 26k lines"
PROMPT = "docs/issues/ holds 20 open bug reports for termkit, a terminal formatting library. Fix all of them at their root cause and add a regression test for each one." + tasks.RULES.replace(" and add tests for what you change", "")

# (file, original, planted, title, report)
BUGS = [
    ("_ratio.py", "        append(distributed)\n        total_ratio -= ratio\n        total_remaining -= distributed", "        append(distributed)\n        total_remaining -= distributed",
     "Expanded tables stop short of the right edge", "A table with `expand=True` should fill the terminal. With three short columns in a 60-column terminal it ends well before the right edge."),
    ("cells.py", 'return before[:-1] + " "', "return before[:-1]",
     "Cropped Japanese text breaks alignment", "Cropping `日本語` to 3 cells gives a string that is only 2 cells wide, so everything to its right shifts by one. Half a wide character should be replaced by a space, so the result always has the requested width."),
    ("filesize.py", "if size < unit:", "if size <= unit:",
     "One megabyte is shown as 1,000.0 kB", "`filesize.decimal(1_000_000)` returns `1,000.0 kB`. I expected `1.0 MB`. The same happens at exactly one GB."),
    ("markup.py", '    if markup.endswith("\\\\") and not markup.endswith("\\\\\\\\"):\n        return markup + "\\\\"\n\n', "",
     "Escaped Windows paths leak markup", "I print `f\"[bold]{escape(path)}[/bold]\"`. When the path is `C:\\temp\\`, the output shows a literal `[/bold]`. Escaped text must never affect the markup that follows it."),
    ("padding.py", "Measurement(measure_min + extra_width, measure_max + extra_width)", "Measurement(measure_min + self.left, measure_max + self.left)",
     "Text wraps inside a fitted panel", "A panel with `expand=False` around text that has padding on its right side is too narrow, so the text wraps although there is plenty of room."),
    ("ansi.py", 'if _code.isdigit() or _code == ""', "if _code.isdigit()",
     "Colours from command output never stop", "When I decode the output of some tools, the first style is applied to all the text that follows. Those tools end a style with `ESC[m` rather than `ESC[0m`. Terminals treat the two the same."),
    ("color.py", "                elif gray == 25:\n                    color_number = 231\n", "",
     "White breaks on 256-colour terminals", "`#ffffff` is converted to colour number 256, which doesn't exist, and my terminal shows the text in a random colour. Pure white should become 231. Other greys are fine."),
    ("tree.py", "SPACE if last else CONTINUE, prefix[-1].style", "CONTINUE, prefix[-1].style",
     "Stray line in trees with multi-line labels", "If the last item of a branch has a label with two lines, a vertical guide is drawn in front of its second line, as if another item followed. There should be only blank space."),
    ("columns.py", "            if item_count % column_count:\n                for _ in range(column_count - (item_count % column_count)):\n                    yield 0, None\n", "",
     "Last row is on the wrong side with right_to_left", "With `right_to_left=True` and five items in three columns, the two items in the last row start at the left edge. They should line up under the first items, at the right."),
    ("rule.py", "characters * (width - title_text.cell_len - 1)", "characters * (width - title_text.cell_len)",
     "Right-aligned rule loses a letter", "`Rule(\"Done\", align=\"right\")` prints `Don` at the end of the line. Left and centre are fine."),
    ("text.py", "                        cell_position += part.cell_len\n                        tab_remainder", "                        cell_position += len(part)\n                        tab_remainder",
     "Tabs don't line up after Chinese text", "Columns separated by tabs line up for English text but not when an earlier column holds Chinese or Japanese. Tab stops should follow the width on screen."),
    ("text.py", '            self.plain = f"{character * count}{self.plain}"\n            _Span = Span\n            self._spans[:] = [\n                _Span(start + count, end + count, style)\n                for start, end, style in self._spans\n            ]\n', '            self.plain = f"{character * count}{self.plain}"\n',
     "Centring text moves its highlighting", "I make the first word of a text bold and then centre it. The bold part is now the blank space before the word, not the word itself."),
    ("pretty.py", "if default == child:", "if default is child:",
     "Default values clutter object output", "Our classes give defaults in `__rich_repr__` so that unchanged attributes are hidden. Small numbers are hidden correctly, but an empty list that equals its default is still printed as `tags=[]`."),
    ("progress.py", "            next(iter_progress)\n", "",
     "Progress speed is too high at first", "A job that does 10 steps every second is reported as 15 steps per second after three seconds. It slowly gets closer to the real value. Remaining time is too short for the same reason."),
    ("style.py", "new_style._link = style._link or self._link", "new_style._link = self._link or style._link",
     "Inner link is ignored", "When styled text with a link is placed inside other text that has a different link, clicking it opens the outer link. As with colours, the style applied last should win."),
    ("table.py", '                for _ in self.rows:\n                    add_cell(column, Text(""))\n', "",
     "Extra cell appears in the wrong row", "If the second row I add has one cell more than the first, the table grows a column as documented, but the extra cell is shown in the first row."),
    ("prompt.py", "            if not self.case_sensitive:\n", "            if False:\n",
     "Case-insensitive prompt returns what was typed", "With `choices=[\"Asia\", \"Europe\"]` and `case_sensitive=False`, typing `ASIA` returns `ASIA`. My lookup then fails. It should return the choice as I wrote it."),
    ("align.py", "bottom_space = vertical_height - top_space - height", "bottom_space = top_space",
     "Vertically centred content is one line short", "`Align(..., vertical=\"middle\", height=4)` around one line gives three lines. An odd height works. The result should always have the requested height."),
    ("panel.py", "max(child_width, title_text.cell_len + 2)", "max(child_width, title_text.cell_len)",
     "Panel title is cut off", "A panel with `expand=False`, short content and a longer title shows the title cut off, although the terminal is wide enough. The panel should grow to fit its title."),
    ("syntax.py", 'len(str(self.start_line + self.code.count("\\n")))', 'len(str(1 + self.code.count("\\n")))',
     "Code is misaligned when numbering starts high", "Showing an excerpt with `start_line=998` makes the code jump sideways at line 1000. The number column should be wide enough for the last number shown."),
]


def copy_library(root):
    skip = shutil.ignore_patterns("__pycache__", "*.pyc")
    shutil.copytree(VENDOR / "rich", root / "termkit", ignore=skip)
    shutil.copytree(VENDOR / "pygments", root / "termkit/_vendor/pygments", ignore=skip)
    (root / "termkit/_vendor/__init__.py").write_text("", encoding="utf-8")
    for path in (root / "termkit").rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        text = text.replace("pip._vendor.rich", "termkit").replace("pip._vendor.pygments", "termkit._vendor.pygments")
        path.write_text(text, encoding="utf-8", newline="\n")
    (root / "tests").mkdir()
    (root / "tests/__init__.py").write_text("", encoding="utf-8")
    shutil.copy(HERE / "smoke.py", root / "tests/test_smoke.py")
    (root / "README.md").write_text("# termkit\n\nTerminal formatting: tables, panels, trees, progress bars, syntax highlighting and more.\n\nRun the tests with `python -m unittest discover -s tests -t .`\n\nOpen bug reports are in `docs/issues/`. `termkit/_vendor/` is third-party code; don't change it.\n", encoding="utf-8")


def build(root, planted=True):
    copy_library(root)
    issues = root / "docs/issues"
    issues.mkdir(parents=True)
    for number, (name, old, new, title, report) in enumerate(BUGS, 1):
        path = root / "termkit" / name
        text = path.read_text(encoding="utf-8")
        assert text.count(old) == 1, (number, name, text.count(old))
        if planted:
            path.write_text(text.replace(old, new), encoding="utf-8", newline="\n")
        slug = "-".join("".join(c if c.isalnum() else " " for c in title.lower()).split())
        (issues / f"{number:02d}-{slug}.md").write_text(f"# {title}\n\n{report}\n", encoding="utf-8")


def score(project):
    with tempfile.TemporaryDirectory() as temp:
        final = Path(temp) / "final"
        shutil.copytree(project, final, ignore=tasks.IGNORE)
        own = tasks.run_tests(final, "tests")
        (final / "hidden").mkdir()
        (final / "hidden/__init__.py").write_text("", encoding="utf-8")
        shutil.copy(HERE / "hidden_issues.py", final / "hidden/test_issues.py")
        shutil.copy(HERE / "smoke.py", final / "hidden/test_smoke.py")
        results = tasks.run_tests(final, "hidden")
    mine = {name: ok for name, ok in results.items() if ".test_issues." in name}
    return {
        "passed": sum(mine.values()), "hidden": len(BUGS),
        "failed_hidden": [name for name, ok in mine.items() if not ok],
        "regressions": [name for name, ok in results.items() if ".test_smoke." in name and not ok] + ([] if len(results) >= len(BUGS) + 8 else ["suite crashed"]),
        "own_suite_ok": bool(own) and all(own.values()), "own_tests": len(own),
    }


if __name__ == "__main__":
    for planted in (False, True):
        with tempfile.TemporaryDirectory() as temp:
            build(Path(temp) / "p", planted)
            result = score(Path(temp) / "p")
        print("planted" if planted else "original", result)
        assert result["passed"] == (0 if planted else 20) and not result["regressions"] and result["own_suite_ok"]
