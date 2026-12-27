"""Basic checks that ship with the project. They pass before any issue is fixed."""
import io
import unittest

from termkit.console import Console
from termkit.markup import render
from termkit.panel import Panel
from termkit.pretty import pretty_repr
from termkit.style import Style
from termkit.syntax import Syntax
from termkit.table import Table
from termkit.text import Text
from termkit.tree import Tree


def show(renderable, width=40, **options):
    console = Console(file=io.StringIO(), width=width, color_system=None, legacy_windows=False, _environ={}, **options)
    console.print(renderable)
    return console.file.getvalue()


class Smoke(unittest.TestCase):
    def test_markup(self):
        self.assertEqual(render("[bold]hi[/bold] there").plain, "hi there")

    def test_table(self):
        table = Table("Name", "Age")
        table.add_row("Ada", "36")
        out = show(table)
        self.assertIn("Ada", out)
        self.assertEqual(len({len(line) for line in out.splitlines()}), 1)

    def test_panel(self):
        self.assertEqual(show(Panel("hello"), width=12).splitlines()[1], "│ hello    │")

    def test_tree(self):
        tree = Tree("root")
        tree.add("a")
        tree.add("b")
        self.assertEqual(show(tree), "root\n├── a\n└── b\n")

    def test_wrap(self):
        self.assertEqual(show(Text("one two three"), width=8), "one two \nthree\n")

    def test_style(self):
        self.assertEqual(str(Style.parse("bold red on blue")), "bold red on blue")

    def test_pretty(self):
        self.assertEqual(pretty_repr({"a": [1, 2]}), "{'a': [1, 2]}")

    def test_syntax(self):
        self.assertIn("x = 1", show(Syntax("x = 1", "python")))


if __name__ == "__main__":
    unittest.main()
