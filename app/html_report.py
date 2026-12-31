"""Standalone HTML report generation (Incomplete first, then Identical)."""

from __future__ import annotations

import html
from datetime import datetime
from pathlib import Path

from . import __version__
from .compare_engine import ComparisonResult, FileRecord

_CSS = """
:root{
  color-scheme:dark;
  --bg:#111113; --elevated:#1C1C1E; --elevated2:#2C2C2E;
  --label:#F5F5F7; --secondary:#A1A1A6; --tertiary:#86868B;
  --separator:rgba(255,255,255,.08);
  --blue:#0A84FF; --green:#30D158; --orange:#FF9F0A; --red:#FF453A;
}
*{box-sizing:border-box}
html,body{background:var(--bg)}
body{margin:0;color:var(--label);
  font-family:"Barlow","SF Pro Text","Segoe UI",-apple-system,Helvetica,Arial,sans-serif;
  -webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility}
a{color:#2997FF}
.wrap{max-width:1180px;margin:0 auto;padding:48px 36px 64px}
.mono{font-family:"SF Mono",ui-monospace,"Cascadia Code",Consolas,monospace}
header.top{display:flex;align-items:flex-end;justify-content:space-between;gap:24px;flex-wrap:wrap}
h1{font-size:38px;line-height:1.1;font-weight:300;letter-spacing:-.02em;margin:0}
h1 strong{font-weight:600}
.version{color:var(--tertiary);font-size:13px;font-weight:500;margin-top:6px}
.meta{margin-top:26px;background:var(--elevated);border:1px solid var(--separator);border-radius:16px;padding:6px 20px}
.meta .row{display:flex;gap:16px;padding:12px 0;border-bottom:1px solid var(--separator);font-size:14px}
.meta .row:last-child{border-bottom:0}
.meta .k{width:150px;flex:0 0 150px;color:var(--secondary);font-weight:600;font-size:12px;text-transform:uppercase;letter-spacing:.06em;padding-top:2px}
.meta .v{font-weight:500;word-break:break-all}
.dot{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:8px;vertical-align:1px}
.summary{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:14px 0 8px}
.stat{background:var(--elevated);border:1px solid var(--separator);border-radius:16px;padding:20px 22px}
.stat .n{font-size:32px;font-weight:300;letter-spacing:-.02em;line-height:1}
.stat .l{color:var(--secondary);font-size:12px;font-weight:600;text-transform:uppercase;letter-spacing:.06em;margin-top:9px}
.toolbar{position:sticky;top:0;z-index:10;margin:26px -36px 0;padding:16px 36px;
  background:rgba(17,17,19,.82);backdrop-filter:blur(20px) saturate(160%);-webkit-backdrop-filter:blur(20px) saturate(160%);
  border-bottom:1px solid var(--separator)}
.search{width:100%;height:42px;border-radius:12px;border:1px solid var(--separator);background:var(--elevated);
  color:var(--label);font:400 15px "Barlow","Segoe UI",sans-serif;padding:0 16px;outline:none}
.search:focus{border-color:var(--blue);box-shadow:0 0 0 3px rgba(10,132,255,.35)}
.search::placeholder{color:var(--tertiary)}
section{margin-top:40px}
h2{font-size:24px;font-weight:600;letter-spacing:-.015em;margin:0;display:flex;align-items:center;gap:12px}
h2 .count{font-size:13px;font-weight:600;color:var(--secondary);
  border:1px solid var(--separator);background:var(--elevated);border-radius:999px;padding:3px 11px}
.sub{color:var(--secondary);font-size:14px;margin:8px 0 0;font-weight:400}
h3{font-size:16px;font-weight:600;margin:28px 0 12px;display:flex;align-items:center;gap:10px}
h3 .count{font-size:12px;font-weight:600;color:var(--secondary)}
table{width:100%;border-collapse:separate;border-spacing:0;background:var(--elevated);
  border:1px solid var(--separator);border-radius:14px;overflow:hidden;font-size:14px}
th{text-align:left;color:var(--secondary);font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:.06em;
  padding:13px 16px;background:rgba(255,255,255,.03);border-bottom:1px solid var(--separator);white-space:nowrap}
td{padding:12px 16px;border-bottom:1px solid var(--separator);vertical-align:top;font-weight:400}
tr:last-child td{border-bottom:0}
tbody tr:hover td{background:rgba(255,255,255,.025)}
td.path{font-weight:500;word-break:break-all}
td.num{white-space:nowrap;text-align:right;font-variant-numeric:tabular-nums}
th.num{text-align:right}
td.sha{font-size:12px;color:var(--secondary);word-break:break-all;max-width:320px}
.pill{display:inline-block;font-size:12px;font-weight:600;border-radius:999px;padding:3px 11px;white-space:nowrap}
.pill.red{background:rgba(255,69,58,.16);color:#FF6961}
.pill.orange{background:rgba(255,159,10,.16);color:#FFB340}
.pill.green{background:rgba(48,209,88,.16);color:#30D158}
.empty{color:var(--tertiary);text-align:center;padding:28px 16px !important;font-weight:500}
footer{margin-top:48px;padding-top:20px;border-top:1px solid var(--separator);color:var(--tertiary);font-size:13px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:10px}
@media(max-width:820px){.summary{grid-template-columns:repeat(2,1fr)}.wrap{padding:32px 18px 48px}.toolbar{margin:22px -18px 0;padding:12px 18px}h1{font-size:30px}table{display:block;overflow-x:auto}}
@media print{body{background:#fff;color:#1d1d1f}table,.stat,.meta{background:#fff}td,th{border-color:#ddd}.toolbar{display:none}}
"""


def format_size(num_bytes: int) -> str:
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB", "PB"):
        if size < 1024 or unit == "PB":
            if unit == "B":
                return f"{num_bytes:,} B"
            return f"{size:,.2f} {unit}"
        size /= 1024
    return f"{num_bytes:,} B"


def _fmt_dt(value: datetime | None) -> str:
    return value.strftime("%Y-%m-%d %H:%M:%S") if value else "—"


def _sha_cell(record: FileRecord) -> str:
    if record.error:
        return f'<span class="mono">{html.escape(record.sha256)}</span>' if record.sha256 else f'<span class="pill red">{html.escape(record.error)}</span>'
    return f'<span class="mono">{html.escape(record.sha256)}</span>'


def _single_table(records: list[FileRecord]) -> str:
    if not records:
        return '<table><tbody><tr><td class="empty">None</td></tr></tbody></table>'
    rows = []
    for i, rec in enumerate(records, 1):
        rows.append(
            "<tr>"
            f'<td class="num">{i}</td>'
            f'<td class="path">{html.escape(rec.rel_path)}</td>'
            f"<td>{html.escape(rec.name)}</td>"
            f'<td class="num">{format_size(rec.size)}</td>'
            f'<td class="sha">{_sha_cell(rec)}</td>'
            "</tr>"
        )
    return (
        "<table><thead><tr>"
        '<th class="num">#</th><th>Relative Path</th><th>File Name</th>'
        '<th class="num">Size</th><th>SHA-256</th>'
        "</tr></thead><tbody>" + "".join(rows) + "</tbody></table>"
    )


def _different_table(result: ComparisonResult) -> str:
    if not result.different:
        return '<table><tbody><tr><td class="empty">None</td></tr></tbody></table>'
    rows = []
    for i, pair in enumerate(result.different, 1):
        pill_class = "orange" if pair.reason == "Size differs" else "red"
        rows.append(
            "<tr>"
            f'<td class="num">{i}</td>'
            f'<td class="path">{html.escape(pair.rel_path)}</td>'
            f"<td>{html.escape(pair.name)}</td>"
            f'<td class="num">{format_size(pair.a.size)}</td>'
            f'<td class="num">{format_size(pair.b.size)}</td>'
            f'<td class="sha">{_sha_cell(pair.a)}</td>'
            f'<td class="sha">{_sha_cell(pair.b)}</td>'
            f'<td><span class="pill {pill_class}">{html.escape(pair.reason)}</span></td>'
            "</tr>"
        )
    return (
        "<table><thead><tr>"
        '<th class="num">#</th><th>Relative Path</th><th>File Name</th>'
        '<th class="num">Folder A</th><th class="num">Folder B</th>'
        "<th>SHA-256 · A</th><th>SHA-256 · B</th><th>Status</th>"
        "</tr></thead><tbody>" + "".join(rows) + "</tbody></table>"
    )


def _identical_table(result: ComparisonResult) -> str:
    if not result.identical:
        return '<table><tbody><tr><td class="empty">None</td></tr></tbody></table>'
    rows = []
    for i, (rec_a, _rec_b) in enumerate(result.identical, 1):
        rows.append(
            "<tr>"
            f'<td class="num">{i}</td>'
            f'<td class="path">{html.escape(rec_a.rel_path)}</td>'
            f"<td>{html.escape(rec_a.name)}</td>"
            f'<td class="num">{format_size(rec_a.size)}</td>'
            f'<td class="sha">{_sha_cell(rec_a)}</td>'
            f'<td><span class="pill green">Identical</span></td>'
            "</tr>"
        )
    return (
        "<table><thead><tr>"
        '<th class="num">#</th><th>Relative Path</th><th>File Name</th>'
        '<th class="num">Size</th><th>SHA-256</th><th>Status</th>'
        "</tr></thead><tbody>" + "".join(rows) + "</tbody></table>"
    )


def build_html(result: ComparisonResult) -> str:
    duration = "—"
    if result.started_at and result.finished_at:
        seconds = (result.finished_at - result.started_at).total_seconds()
        duration = f"{seconds:,.2f} s"

    meta_rows = "".join(
        f'<div class="row"><div class="k">{html.escape(k)}</div><div class="v">{html.escape(v)}</div></div>'
        for k, v in [
            ("Folder A", result.folder_a),
            ("Folder B", result.folder_b),
            ("Generated", _fmt_dt(result.updated_at or result.finished_at)),
            ("Duration", duration),
            ("Files in A", f"{result.total_a:,}  ({format_size(result.total_size_a)})"),
            ("Files in B", f"{result.total_b:,}  ({format_size(result.total_size_b)})"),
            ("SHA-256", "Computed for every file on both sides"),
        ]
    )

    stats = "".join(
        f'<div class="stat"><div class="n">{count:,}</div><div class="l"><span class="dot" style="background:{color}"></span>{label}</div></div>'
        for count, label, color in [
            (result.incomplete_count, "Incomplete", "#FF9F0A"),
            (len(result.only_a), "Only in A", "#FF453A"),
            (len(result.only_b), "Only in B", "#FF9F0A"),
            (len(result.identical), "Identical", "#30D158"),
        ]
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Folder Compare Report</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Barlow:wght@200;300;400;500;600;700&display=swap" rel="stylesheet">
<style>{_CSS}</style>
</head>
<body>
<div class="wrap">
  <header class="top">
    <div>
      <h1>Folder <strong>Compare</strong></h1>
      <div class="version">Report · v{html.escape(__version__)}</div>
    </div>
  </header>

  <div class="meta">{meta_rows}</div>
  <div class="summary">{stats}</div>

  <div class="toolbar"><input id="filter" class="search" type="search" placeholder="Filter by name or path…" autocomplete="off"></div>

  <section>
    <h2><span class="dot" style="background:#FF9F0A;width:10px;height:10px"></span>Incomplete Files <span class="count">{result.incomplete_count:,}</span></h2>
    <p class="sub">Missing in one folder, or present in both with a different size or SHA-256.</p>

    <h3>Only in Folder A <span class="count">Missing in B · {len(result.only_a):,}</span></h3>
    {_single_table(result.only_a)}

    <h3>Only in Folder B <span class="count">Missing in A · {len(result.only_b):,}</span></h3>
    {_single_table(result.only_b)}

    <h3>Different <span class="count">In both · {len(result.different):,}</span></h3>
    {_different_table(result)}
  </section>

  <section>
    <h2><span class="dot" style="background:#30D158;width:10px;height:10px"></span>Identical Files <span class="count">{len(result.identical):,}</span></h2>
    <p class="sub">Same relative path, same size, same SHA-256.</p>
    {_identical_table(result)}
  </section>

  <footer>
    <span>Folder Compare v{html.escape(__version__)}</span>
    <span>SHA-256 · Size · Name</span>
  </footer>
</div>
<script>
(function(){{
  var input=document.getElementById('filter');
  if(!input) return;
  input.addEventListener('input',function(){{
    var q=input.value.trim().toLowerCase();
    document.querySelectorAll('tbody tr').forEach(function(tr){{
      if(tr.querySelector('.empty')) {{ tr.style.display=''; return; }}
      tr.style.display=(!q||tr.textContent.toLowerCase().indexOf(q)>=-1)?'':'none';
    }});
  }});
}})();
</script>
</body>
</html>
"""


def write_html_report(result: ComparisonResult, output_path: str | Path) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(build_html(result), encoding="utf-8")
    return path
