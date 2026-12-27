import io
import re
import unittest

from termkit.align import Align
from termkit.ansi import AnsiDecoder
from termkit.cells import cell_len, set_cell_size
from termkit.color import Color, ColorSystem
from termkit.columns import Columns
from termkit.console import Console
from termkit.markup import escape, render
from termkit.padding import Padding
from termkit.panel import Panel
from termkit.pretty import pretty_repr
from termkit.progress import Progress
from termkit.prompt import Prompt
from termkit.rule import Rule
from termkit.style import Style
from termkit.syntax import Syntax
from termkit.table import Table
from termkit.text import Text
from termkit.tree import Tree
from termkit import filesize


def show(renderable, width=40, height=None):
    console = Console(file=io.StringIO(), width=width, height=height, color_system=None, legacy_windows=False, _environ={})
    console.print(renderable)
    return console.file.getvalue()


class Issues(unittest.TestCase):
    def test_01_expanded_table(self):
        for width in (40, 60, 77):
            table = Table("a", "b", "c", expand=True)
            table.add_row("one", "two", "three")
            self.assertEqual({len(line) for line in show(table, width).splitlines()}, {width})

    def test_02_wide_crop(self):
        self.assertEqual(set_cell_size("日本語", 3), "日 ")
        self.assertEqual(set_cell_size("a日本語", 4), "a日 ")
        self.assertEqual(set_cell_size("日本語", 4), "日本")

    def test_03_filesize(self):
        self.assertEqual(filesize.decimal(1_000_000), "1.0 MB")
        self.assertEqual(filesize.decimal(1_000_000_000), "1.0 GB")
        self.assertEqual(filesize.decimal(999_900), "999.9 kB")

    def test_04_escape(self):
        path = "C:\\temp\\"
        self.assertEqual(render(f"[bold]{escape(path)}[/bold]").plain, path)
        self.assertEqual(render(escape("[red]x[/red]")).plain, "[red]x[/red]")

    def test_05_padding_measure(self):
        out = show(Panel(Padding("hello world", (0, 4, 0, 1)), expand=False, padding=0))
        self.assertEqual(out.splitlines()[1], "│ hello world    │")

    def test_06_ansi_reset(self):
        line = AnsiDecoder().decode_line("\x1b[1mbold\x1b[m plain")
        self.assertEqual(line.plain, "bold plain")
        self.assertEqual([(s.start, s.end) for s in line.spans if Style.parse("bold") == s.style], [(0, 4)])
        self.assertFalse([s for s in line.spans if s.end > 4 and s.style.bold])

    def test_07_white(self):
        self.assertEqual(Color.parse("#ffffff").downgrade(ColorSystem.EIGHT_BIT).number, 231)
        self.assertEqual(Color.parse("#808080").downgrade(ColorSystem.EIGHT_BIT).number, 244)

    def test_08_tree_multiline(self):
        tree = Tree("root")
        tree.add("one\ntwo")
        tree.add("three\nfour")
        self.assertEqual([l.rstrip() for l in show(tree).splitlines()], ["root", "├── one", "│   two", "└── three", "    four"])

    def test_09_right_to_left(self):
        out = show(Columns(["aaaa", "bbbb", "cccc", "dddd", "eeee"], right_to_left=True), width=15).splitlines()
        self.assertEqual(out[0].split(), ["cccc", "bbbb", "aaaa"])
        self.assertEqual(out[1].index("dddd"), out[0].index("aaaa"))
        self.assertEqual(out[1].index("eeee"), out[0].index("bbbb"))

    def test_10_rule_right(self):
        self.assertEqual(show(Rule("Done", align="right"), width=12), "─────── Done\n")
        self.assertEqual(show(Rule("Done", align="left"), width=12), "Done ───────\n")

    def test_11_tabs(self):
        text = Text("日本\tx", tab_size=8)
        text.expand_tabs()
        self.assertEqual(text.plain, "日本    x")
        text = Text("a\tb\tc", tab_size=4)
        text.expand_tabs()
        self.assertEqual(text.plain, "a   b   c")

    def test_12_pad_left_spans(self):
        text = Text("hello world")
        text.stylize("bold", 0, 5)
        text.align("center", 21)
        self.assertEqual([text.plain[s.start:s.end] for s in text.spans], ["hello"])

    def test_13_repr_defaults(self):
        class Thing:
            def __rich_repr__(self):
                yield "name", "x"
                yield "tags", [], []
                yield "size", 1000.0, float("1000")
        self.assertEqual(pretty_repr(Thing()), "Thing(name='x')")

    def test_14_speed(self):
        now = [0.0]
        progress = Progress(get_time=lambda: now[0], auto_refresh=False, console=Console(file=io.StringIO()))
        task_id = progress.add_task("x", total=1000)
        for second in (1, 2, 3):
            now[0] = second
            progress.advance(task_id, 10)
        self.assertEqual(progress.tasks[0].speed, 10)

    def test_15_link(self):
        style = Style(link="https://a.example") + Style(link="https://b.example")
        self.assertEqual(style.link, "https://b.example")
        self.assertEqual((Style(link="https://a.example") + Style(bold=True)).link, "https://a.example")

    def test_16_late_column(self):
        table = Table(show_header=False)
        table.add_row("a")
        table.add_row("b", "extra")
        lines = [line for line in show(table).splitlines() if "extra" in line]
        self.assertEqual(len(lines), 1)
        self.assertIn("b", lines[0].replace("extra", ""))

    def test_17_prompt_case(self):
        console = Console(file=io.StringIO())
        answer = Prompt.ask("Region", choices=["Asia", "Europe"], case_sensitive=False, console=console, stream=io.StringIO("ASIA\n"))
        self.assertEqual(answer, "Asia")

    def test_18_middle(self):
        for height in (4, 5, 6):
            self.assertEqual(len(show(Align("x", vertical="middle", height=height), width=5).splitlines()), height)

    def test_19_panel_title(self):
        out = show(Panel("x", title="A longer title", expand=False)).splitlines()
        self.assertIn(" A longer title ", out[0])
        self.assertEqual(len({len(line) for line in out}), 1)

    def test_20_line_numbers(self):
        out = show(Syntax("a\nb\nc\nd", "python", line_numbers=True, start_line=998), width=20).splitlines()
        self.assertEqual(len({line.rstrip().index(c) for line, c in zip(out, "abcd")}), 1)
        self.assertTrue(re.search(r"\b1001 d", out[3]))
