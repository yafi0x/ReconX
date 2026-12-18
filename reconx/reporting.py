"""Self-contained, structured HTML report generation for ReconX."""
import html
import json
from pathlib import Path
from typing import Any


def _format_label(value: str) -> str:
    """Turn machine-readable keys into readable labels."""
    return value.replace("_", " ").replace("-", " ").strip().title()


def _render_table(rows: list[dict[str, Any]]) -> str:
    """Render a list of dictionaries as an escaped HTML table."""
    columns = list(dict.fromkeys(key for row in rows for key in row))
    if not columns:
        return '<p class="empty">No results found.</p>'

    is_technology_table = {"name", "category", "confidence", "evidence"}.issubset({str(key).lower() for key in columns})
    table_class = "data-table technology-table" if is_technology_table else "data-table"
    head = "".join(f"<th scope=\"col\">{html.escape(_format_label(str(key)))}</th>" for key in columns)
    body_rows = []
    for row in rows:
        cells = []
        for key in columns:
            value = row.get(key, "")
            cells.append(f"<td>{_render_value(value)}</td>")
        body_rows.append("<tr>" + "".join(cells) + "</tr>")
    return (
        f'<div class="table-wrap"><table class="{table_class}"><thead><tr>'
        + head
        + "</tr></thead><tbody>"
        + "".join(body_rows)
        + "</tbody></table></div>"
    )


def _render_value(value: Any, key: str | None = None) -> str:
    """Render arbitrary report data as readable, safely escaped HTML."""
    if value is None:
        return '<span class="muted">—</span>'
    if isinstance(value, bool):
        return html.escape(str(value))
    if isinstance(value, dict):
        if not value:
            return '<span class="muted">No data</span>'
        # Keep complex module objects out of table cells. Nested tables force
        # browsers to shrink sibling columns until long values wrap vertically.
        if any(isinstance(item, dict) for item in value.values()):
            cards = []
            for item_key, item_value in value.items():
                cards.append(
                    '<section class="object-card">'
                    f'<h3>{html.escape(_format_label(str(item_key)))}</h3>'
                    f'<div class="object-content">{_render_value(item_value, str(item_key))}</div>'
                    '</section>'
                )
            return '<div class="object-list">' + "".join(cards) + '</div>'
        rows = []
        for item_key, item_value in value.items():
            rows.append(
                "<tr>"
                f'<th scope="row">{html.escape(_format_label(str(item_key)))}</th>'
                f"<td>{_render_value(item_value, str(item_key))}</td>"
                "</tr>"
            )
        return '<div class="table-wrap"><table class="key-value"><tbody>' + "".join(rows) + "</tbody></table></div>"
    if isinstance(value, list):
        if not value:
            return '<span class="muted">None</span>'
        if all(isinstance(item, dict) for item in value):
            return _render_table(value)
        return "<ul>" + "".join(f"<li>{_render_value(item)}</li>" for item in value) + "</ul>"
    text = html.escape(str(value))
    if key and key.lower() in {"note", "description", "message", "error"}:
        return f'<p class="note">{text}</p>'
    return text


def _render_section(key: str, value: Any) -> str:
    """Render one top-level result field as a report section."""
    label = html.escape(_format_label(key))
    return f'<section class="result-section"><h2>{label}</h2>{_render_value(value, key)}</section>'


def save_html_report(report: dict, json_path: str | Path) -> Path:
    """Write a structured, responsive HTML companion beside the JSON report."""
    output_path = Path(json_path).with_suffix(".html")
    target = html.escape(str(report.get("target", "Unknown target")))
    module = html.escape(str(report.get("module", "Reconnaissance report")))
    generated_at = html.escape(str(report.get("generated_at", "Unknown")))
    title = html.escape(f"ReconX Report - {report.get('target', 'Unknown target')}")

    excluded = {"tool", "module", "target", "generated_at"}
    result_fields = [(key, value) for key, value in report.items() if key not in excluded]
    if result_fields:
        sections = "".join(_render_section(str(key), value) for key, value in result_fields)
    else:
        sections = '<p class="empty">This report contains no result data.</p>'

    document = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<title>{title}</title>
<style>
:root {{
  color-scheme: light;
  font-family: Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
  color: #172033; background: #f3f6fb;
  font-synthesis: none; text-rendering: optimizeLegibility;
}}
* {{ box-sizing: border-box; }}
body {{ max-width: 1100px; margin: 0 auto; padding: 36px 20px; line-height: 1.6; }}
header {{ padding: 28px; border-radius: 16px; color: #fff; background: #172554; box-shadow: 0 8px 24px #17255420; }}
header h1 {{ margin: 0 0 6px; font-size: clamp(1.7rem, 4vw, 2.4rem); }}
header p {{ margin: 0; color: #dbeafe; }}
.meta {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; margin: 18px 0 26px; }}
.meta-card {{ padding: 16px 18px; background: #fff; border: 1px solid #e1e7f0; border-radius: 12px; overflow-wrap: anywhere; }}
.label {{ display: block; margin-bottom: 5px; color: #64748b; font-size: .76rem; font-weight: 700; letter-spacing: .07em; text-transform: uppercase; }}
.result-section {{ margin: 18px 0; padding: 22px; background: #fff; border: 1px solid #e1e7f0; border-radius: 14px; box-shadow: 0 3px 12px #17255408; }}
h2 {{ margin: 0 0 14px; font-size: 1.15rem; }}
.table-wrap {{ width: 100%; overflow-x: auto; }}
table {{ width: 100%; border-collapse: collapse; font-size: .94rem; }}
.table-wrap {{ max-width: 100%; }}
.data-table {{ min-width: 560px; }}
.technology-table {{ table-layout: fixed; }}
.technology-table th:nth-child(1) {{ width: 24%; }}
.technology-table th:nth-child(2) {{ width: 22%; }}
.technology-table th:nth-child(3) {{ width: 18%; }}
.technology-table th:nth-child(4) {{ width: 36%; }}
.key-value {{ table-layout: fixed; }}
.key-value th {{ width: 32%; color: #475569; font-weight: 650; }}
.key-value td {{ width: 68%; }}
th, td {{ padding: 11px 13px; border-bottom: 1px solid #e8edf4; text-align: left; vertical-align: top; overflow-wrap: anywhere; word-break: normal; }}
thead th {{ color: #475569; background: #f5f7fb; font-size: .78rem; letter-spacing: .04em; text-transform: uppercase; }}
.object-list {{ display: grid; grid-template-columns: minmax(0, 1fr); gap: 14px; min-width: 0; }}
.object-card {{ min-width: 0; padding: 14px; border: 1px solid #e8edf4; border-radius: 10px; background: #fbfcfe; }}
.object-card h3 {{ margin: 0 0 10px; color: #334155; font-size: .98rem; }}
.object-content, .object-content * {{ min-width: 0; }}
.object-content {{ overflow-wrap: anywhere; }}
.object-content .table-wrap {{ width: 100%; }}
.object-content .key-value th {{ width: 32%; }}
tr:last-child th, tr:last-child td {{ border-bottom: 0; }}
ul {{ margin: 0; padding-left: 1.25rem; }}
li + li {{ margin-top: 5px; }}
.note {{ margin: 8px 0 0; padding: 12px 14px; color: #654d16; background: #fff8e6; border-left: 3px solid #eab308; border-radius: 6px; }}
.muted, .empty {{ color: #64748b; }}
footer {{ margin: 26px 2px 0; color: #64748b; font-size: .85rem; text-align: center; }}
@media (max-width: 600px) {{
  body {{ padding: 18px 12px; }}
  header, .result-section {{ padding: 18px; }}
  .key-value th {{ width: 38%; }}
  .data-table {{ min-width: 520px; }}
  .object-card {{ padding: 12px; }}
}}
@media print {{
  :root {{ background: #fff; }}
  body {{ max-width: none; padding: 0; }}
  header, .result-section, .meta-card {{ box-shadow: none; break-inside: avoid; }}
}}
</style>
</head>
<body>
<header><h1>ReconX Report</h1><p>{module}</p></header>
<section class="meta" aria-label="Report details">
<div class="meta-card"><span class="label">Target</span>{target}</div>
<div class="meta-card"><span class="label">Generated (UTC)</span>{generated_at}</div>
<div class="meta-card"><span class="label">Report type</span>{module}</div>
</section>
<main aria-label="Scan results">
{sections}
</main>
<footer>Generated by ReconX. Verify findings before taking action.</footer>
</body>
</html>
"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(document, encoding="utf-8")
    return output_path
