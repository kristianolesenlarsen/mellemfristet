"""The report's own page layout: cover, chapters, boxes, figures and tables.

Built like a classic Danish government report (numbered exhibits in grey boxes with
"Anm." and "Kilde" below), but with its own colours and a clear statement that it is
independent. The style sheet is report/report.css. Text shown to readers is in Danish.
"""

import base64
import html
import json
import re

import pandas as pd
import plotly.graph_objects as go

from mellemfristet.figures import number


def _inline(text: str) -> str:
    """Escapes text and turns [name](https://...) and *emphasis* into HTML."""
    text = html.escape(text, quote=False)
    text = re.sub(r"\[([^\]]+)\]\((https://[^)\s\"]+)\)", r'<a href="\2">\1</a>', text)
    return re.sub(r"\*([^*]+)\*", r"<em>\1</em>", text)


def _slug(text: str) -> str:
    plain = text.lower().translate(str.maketrans({"æ": "ae", "ø": "oe", "å": "aa"}))
    return re.sub(r"[^a-z0-9]+", "-", plain).strip("-")


def table_html(table: pd.DataFrame, bold: tuple = ()) -> str:
    """A table with text cells. Rows without any values are printed as subheadings."""
    head = "".join(f'<th scope="col">{html.escape(str(c))}</th>' for c in table.columns)
    rows = []
    for name, row in table.iterrows():
        label = html.escape(str(name))
        if row.isna().all():
            rows.append(
                f'<tr class="group"><th scope="rowgroup" colspan="{len(row) + 1}">{label}</th></tr>'
            )
            continue
        cells = "".join(f"<td>{html.escape(str(v))}</td>" for v in row)
        kind = ' class="strong"' if name in bold else ""
        rows.append(f'<tr{kind}><th scope="row">{label}</th>{cells}</tr>')
    return (
        f'<div class="scroll"><table><thead><tr><td></td>{head}</tr></thead>'
        f"<tbody>{''.join(rows)}</tbody></table></div>"
    )


class Report:
    """Numbers chapters and exhibits. The chart library is included only once."""

    def __init__(self):
        self._library = True
        self._chapter = self._section = 0
        self._count = {"Figur": 0, "Tabel": 0, "Boks": 0}

    # --- Text structure ---

    def cover(self, title: str, subtitle: str, status: str, line: pd.Series) -> str:
        """Front page. The drawing is the structural balance itself."""
        low, high = min(line.min(), 0), line.max()
        step = 1200 / (len(line) - 1)
        points = [(i * step, 300 - 260 * (v - low) / (high - low)) for i, v in enumerate(line)]
        path = " ".join(f"L{x:.0f},{y:.0f}" for x, y in points)
        return (
            '<header class="cover"><div class="cover-top">'
            f'<p class="cover-kind">Uafhængig fremskrivning</p><h1>{html.escape(title)}</h1>'
            f'<p class="cover-sub">{html.escape(subtitle)}</p>'
            f'<p class="cover-status">{html.escape(status)}</p></div>'
            '<svg viewBox="0 0 1200 320" preserveAspectRatio="none" aria-hidden="true">'
            f'<path d="M0,320 {path} L1200,320 Z"/></svg></header>'
        )

    def chapter(self, title: str, numbered: bool = True) -> str:
        if numbered:
            self._chapter += 1
        self._section = 0
        self._count = dict.fromkeys(self._count, 0)
        label = f"{self._chapter}. " if numbered else ""
        return f'<h1 class="chapter" id="{_slug(title)}">{label}{html.escape(title)}</h1>'

    def section(self, title: str) -> str:
        self._section += 1
        label = f"{self._chapter}.{self._section}"
        return f'<h2 id="{_slug(title)}">{label} {html.escape(title)}</h2>'

    # --- Exhibits ---

    def _exhibit(self, kind: str, title: str, unit: str, body: str, note: str, source: str) -> str:
        self._count[kind] += 1
        # The summary comes before chapter 1 and has at most one exhibit of each kind
        label = f"{kind} {self._chapter}.{self._count[kind]}" if self._chapter else kind
        notes = "".join(
            f"<dt>{name}:</dt><dd>{_inline(text)}</dd>"
            for name, text in (("Anm.", note), ("Kilde", source))
            if text
        )
        return (
            f'<figure class="exhibit {kind.lower()}"><figcaption><span class="label">{label}</span>'
            f'<span class="title">{html.escape(title)}</span>'
            + (f'<span class="unit">{html.escape(unit)}</span>' if unit else "")
            + f"</figcaption>{body}</figure>"
            + (f'<dl class="notes">{notes}</dl>' if notes else "")
        )

    def figure(self, drawn: tuple, title: str, unit: str, *, note="", source="") -> str:
        """`drawn` is the figure and its table, as returned by the functions in figures.py."""
        fig, table = drawn
        return self._exhibit(
            "Figur", title, unit, self._chart(fig) + numbers(table, _slug(title)), note, source
        )

    def tool(self, drawn: tuple, settings: dict, title: str, unit: str, *, note="", source=""):
        """A figure with sliders and boxes. The calculation is in report/report.js.html.

        `settings` has a list of sliders, a list of boxes and the effect of one step of
        each, in the order of the years in the figure.
        """
        fig, table = drawn
        name = _slug(title)
        sliders = "".join(
            f"<label><span>{html.escape(s['name'])}</span><output></output>"
            f'<input type="range" min="{s["low"]}" max="{s["high"]}" step="{s["step"]}" '
            f'value="{s["start"]}"></label>'
            for s in settings["sliders"]
        )
        boxes = "".join(
            f'<label><input type="checkbox" checked>{html.escape(box["name"])}</label>'
            for box in settings["boxes"]
        )
        # No text can end the script element early
        values = json.dumps(settings, ensure_ascii=False).replace("<", "\\u003c")
        body = (
            f'<div class="tool" data-chart="{name}">{self._chart(fig, name)}'
            f'<p class="answer" aria-live="polite"></p><div class="sliders">{sliders}</div>'
            f'<fieldset class="boxes"><legend>Aftaler, der er regnet med</legend>{boxes}</fieldset>'
            '<button type="button">Nulstil</button>'
            f'<script type="application/json">{values}</script></div>'
        )
        return self._exhibit("Figur", title, unit, body + numbers(table, name), note, source)

    def table(
        self, table: pd.DataFrame, title: str, unit="", *, bold=(), note="", source="", text=False
    ) -> str:
        """`text` is for tables with more words than numbers."""
        body = table_html(table, bold)
        if text:
            body = body.replace("<table>", '<table class="text">', 1)
        return self._exhibit("Tabel", title, unit, body, note, source)

    def box(self, title: str, *paragraphs: str) -> str:
        """Paragraphs starting with '<' are used as they are."""
        body = "".join(p if p.startswith("<") else f"<p>{_inline(p)}</p>" for p in paragraphs)
        return self._exhibit("Boks", title, "", body, "", "")

    def _chart(self, fig: go.Figure, name: str | None = None) -> str:
        chart = fig.to_html(
            div_id=name,
            full_html=False,
            include_plotlyjs=self._library,
            config={"displayModeBar": False, "responsive": True},
        )
        self._library = False
        return chart


def numbers(table: pd.DataFrame, filename: str) -> str:
    """The figures behind a chart, folded, with a download link."""
    rounded = table.round(2).rename_axis(columns=None)
    rounded.index.name = None
    csv = rounded.to_csv(sep=";", decimal=",", index_label="År" if table.index.name else "Post")
    link = base64.b64encode(("\ufeff" + csv).encode()).decode()
    shown = rounded.map(lambda v: "" if pd.isna(v) else number(v))
    return (
        f"<details><summary>Vis tal</summary>{table_html(shown)}"
        f'<p><a download="{html.escape(filename)}.csv" '
        f'href="data:text/csv;base64,{link}">Hent som CSV</a></p></details>'
    )


def key_figures(items: list[tuple[str, str, str]]) -> str:
    """A row of headline numbers: value, what it is, and a short comment."""
    cells = "".join(
        f"<div><strong>{html.escape(value)}</strong><span>{html.escape(name)}</span>"
        f"<small>{html.escape(comment)}</small></div>"
        for value, name, comment in items
    )
    return f'<div class="key-figures">{cells}</div>'


def flow(steps: list[tuple[str, str, bool]]) -> str:
    """How the calculation fits together. Each step: name, explanation, finished or not."""
    cells = "".join(
        f'<li class="{"done" if done else "todo"}"><b>{html.escape(name)}</b>'
        f"<span>{html.escape(text)}</span><i>{'Færdig' if done else 'På vej'}</i></li>"
        for name, text, done in steps
    )
    return f'<ol class="flow">{cells}</ol>'
