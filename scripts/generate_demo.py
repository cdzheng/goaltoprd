# 作者：zhengcandan
#!/usr/bin/env python3
"""
Goal-to-PRD HTML Demo Generator

Reads demo_config.json (AI-generated from PRD),
selects matching template, and assembles a complete
single-file interactive HTML demo.

Usage:
  python generate_demo.py <demo_config.json> [output_dir]

The output file is: <output_dir>/DEMO_<project>_<date>.html
"""

import json
import sys
import re
from datetime import datetime
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = SCRIPT_DIR / "templates"

MOJIBAKE_MARKERS = (
    "�", "鈹", "馃", "鎻", "鍙", "纭", "璇烽", "鎼滅",
    "椤甸", "鏈", "灏忕", "绉诲", "鐢", "寰", "澶", "浣", "楂"
)
REQUIRED_TEMPLATE_FILES = ("manifest.json", "scaffold.html", "theme.css", "components.js")
REQUIRED_PLACEHOLDERS = (
    "{{PROJECT_NAME}}", "{{LOGO_TEXT}}", "{{THEME_CSS}}",
    "{{PAGES}}", "{{SIDEBAR}}", "{{MODALS}}", "{{COMPONENTS_JS}}"
)


def load_template_index():
    idx_path = TEMPLATES_DIR / "template_index.json"
    return json.loads(read_text_compat(idx_path))


def read_text_compat(path):
    """Read template text with a small encoding fallback for legacy files."""
    for encoding in ("utf-8-sig", "utf-8", "gbk"):
        try:
            with open(path, "r", encoding=encoding) as f:
                return f.read()
        except UnicodeDecodeError:
            continue
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def match_template(config, index):
    """
    Match most suitable template based on:
    1. Explicit template name in config (highest priority)
    2. Platform field (mobile 鈫?mobile-h5, dashboard 鈫?data-dashboard)
    3. Business type keyword match against template keywords
    """
    templates = index["templates"]

    # Priority 0: Explicit template name
    explicit = config.get("template")
    if explicit and explicit in templates:
        return explicit, templates[explicit]

    # Priority 1: Platform hint
    platform = config.get("platform", "").lower()
    if platform in ("小程序", "app", "mobile", "h5", "移动端"):
        return "mobile-h5", templates["mobile-h5"]

    # Priority 2: Business type keyword match
    biz_type = config.get("businessType", "").lower()
    biz_desc = config.get("description", "").lower()
    combined_text = f"{biz_type} {biz_desc}"

    scores = {}
    for tid, t in templates.items():
        score = 0
        for kw in t.get("keywords", []):
            if kw.lower() in combined_text:
                score += 1
        scores[tid] = score

    best = max(scores, key=scores.get)
    if scores[best] > 0:
        return best, templates[best]

    # Priority 3: default to enterprise-light
    return "enterprise-light", templates["enterprise-light"]


def load_template(template_id):
    """Load scaffold.html, theme.css, components.js from template dir."""
    tmpl_dir = TEMPLATES_DIR / template_id
    files = {}
    for name in REQUIRED_TEMPLATE_FILES:
        fpath = tmpl_dir / name
        if fpath.exists():
            files[name] = read_text_compat(fpath)
    return files


def has_mojibake(text):
    return [marker for marker in MOJIBAKE_MARKERS if marker in text]


def validate_template_files(template_id, template_files):
    """Fail fast when a template is missing required files or has corrupted text."""
    errors = []
    for name in REQUIRED_TEMPLATE_FILES:
        if name not in template_files:
            errors.append(f"{template_id}/{name} is missing")

    scaffold = template_files.get("scaffold.html", "")
    for placeholder in REQUIRED_PLACEHOLDERS:
        if placeholder not in scaffold:
            errors.append(f"{template_id}/scaffold.html missing placeholder {placeholder}")

    for name, content in template_files.items():
        markers = has_mojibake(content)
        if markers:
            errors.append(f"{template_id}/{name} contains mojibake markers: {', '.join(markers[:5])}")

    manifest_text = template_files.get("manifest.json")
    if manifest_text:
        try:
            manifest = json.loads(manifest_text)
        except json.JSONDecodeError as exc:
            errors.append(f"{template_id}/manifest.json is invalid JSON: {exc}")
        else:
            for key in ("name", "version", "style", "layout"):
                if key not in manifest:
                    errors.append(f"{template_id}/manifest.json missing key: {key}")

    js = template_files.get("components.js", "")
    if js.count("'") % 2 != 0 or js.count('"') % 2 != 0:
        errors.append(f"{template_id}/components.js has an odd quote count")

    return errors


def validate_config(config):
    errors = []
    pages = config.get("pages")
    if not isinstance(pages, list) or not pages:
        errors.append("config.pages must be a non-empty list")
    else:
        seen_ids = set()
        for index, page in enumerate(pages):
            pid = page.get("id")
            if not pid:
                errors.append(f"pages[{index}].id is required")
            elif pid in seen_ids:
                errors.append(f"duplicate page id: {pid}")
            seen_ids.add(pid)
            if not page.get("title"):
                errors.append(f"pages[{index}].title is required")
            if "sections" not in page or not isinstance(page["sections"], list):
                errors.append(f"pages[{index}].sections must be a list")
            else:
                errors.extend(validate_sections(page["sections"], f"pages[{index}].sections"))
    return errors


def validate_sections(sections, path):
    errors = []
    for index, section in enumerate(sections):
        section_path = f"{path}[{index}]"
        stype = section.get("type")
        if not stype:
            errors.append(f"{section_path}.type is required")
            continue

        if stype == "stat-cards" and not section.get("cards"):
            errors.append(f"{section_path}.cards is required for stat-cards")
        elif stype == "data-table":
            if not section.get("id"):
                errors.append(f"{section_path}.id is required for data-table")
            if not section.get("columns") or not section.get("rows"):
                errors.append(f"{section_path}.columns and rows are required for data-table")
        elif stype == "form" and not section.get("fields"):
            errors.append(f"{section_path}.fields is required for form")
        elif stype == "chart-area" and not section.get("charts"):
            errors.append(f"{section_path}.charts is required for chart-area")
        elif stype == "timeline" and not section.get("items"):
            errors.append(f"{section_path}.items is required for timeline")
        elif stype == "tabs" and not section.get("tabs"):
            errors.append(f"{section_path}.tabs is required for tabs")
        elif stype == "grid-cards" and not section.get("cards"):
            errors.append(f"{section_path}.cards is required for grid-cards")
        elif stype == "list" and not section.get("items"):
            errors.append(f"{section_path}.items is required for list")
    return errors


def validate_output_html(html, pages):
    errors = []
    markers = has_mojibake(html)
    if markers:
        errors.append(f"output HTML contains mojibake markers: {', '.join(markers[:8])}")
    for placeholder in REQUIRED_PLACEHOLDERS:
        if placeholder in html:
            errors.append(f"output HTML still contains placeholder {placeholder}")
    if "function navigateTo" not in html:
        errors.append("output HTML missing navigation JS")
    if "modal-overlay" not in html or ".modal-overlay.show" not in html:
        errors.append("output HTML missing modal markup or CSS")
    for page in pages:
        pid = page.get("id")
        if pid and f'id="page-{pid}"' not in html:
            errors.append(f"output HTML missing rendered page: {pid}")
    return errors


def fail_if_errors(errors, heading):
    if not errors:
        return
    print(f"Error: {heading}", file=sys.stderr)
    for error in errors:
        print(f"- {error}", file=sys.stderr)
    sys.exit(1)


def generate_page_html(page, config):
    """Generate HTML for a single page based on its config."""
    ptype = page.get("type", "dashboard")
    title = page.get("title", "未命名页面")
    sections = page.get("sections", [])

    html_parts = []

    for sec in sections:
        stype = sec.get("type", "text")
        if stype == "stat-cards":
            html_parts.append(_render_stat_cards(sec))
        elif stype == "data-table":
            html_parts.append(_render_data_table(sec))
        elif stype == "form":
            html_parts.append(_render_form(sec))
        elif stype == "chart-area":
            html_parts.append(_render_chart_area(sec))
        elif stype == "timeline":
            html_parts.append(_render_timeline(sec))
        elif stype == "tabs":
            html_parts.append(_render_tabs(sec))
        elif stype == "text":
            html_parts.append(f'<div class="section-text">{sec.get("content", "")}</div>')
        elif stype == "list":
            html_parts.append(_render_list(sec))
        elif stype == "grid-cards":
            html_parts.append(_render_grid_cards(sec))
        else:
            html_parts.append(f'<!-- Unknown section type: {stype} -->')

    return "\n".join(html_parts)


def _render_stat_cards(sec):
    cards = sec.get("cards", [])
    cols = sec.get("columns", min(len(cards), 4))
    items = []
    for c in cards:
        trend = c.get("trend", "")
        trend_class = "up" if "▲" in trend or "+" in trend else "down" if ("▼" in trend or "-" in trend) else ""
        trend_html = f'<span class="stat-trend {trend_class}">{trend}</span>' if trend else ""
        items.append(f"""<div class="stat-card">
  <div class="stat-label">{c.get("label", "")}</div>
  <div class="stat-value">{c.get("value", "")}{trend_html}</div>
  <div class="stat-sub">{c.get("sub", "")}</div>
</div>""")

    return f"""<div class="stat-cards-grid cols-{cols}">
{chr(10).join(items)}
</div>"""


def _render_data_table(sec):
    """Render a data table with optional search + sort."""
    columns = sec.get("columns", [])
    rows = sec.get("rows", [])
    searchable = sec.get("searchable", False)
    sortable = sec.get("sortable", False)
    table_id = sec.get("id", "table_1")

    # Search bar
    search_html = ""
    if searchable:
        search_placeholder = sec.get("searchPlaceholder", f"搜索 {table_id}...")
        search_html = f'<div class="table-search"><input type="text" class="search-input" placeholder="{search_placeholder}" oninput="filterTable(this, \'{table_id}\')" /></div>'

    # Headers
    sort_fn = f"sortTable(this, '{table_id}')" if sortable else ""
    headers = "".join(f'<th data-sortable="{str(sortable).lower()}" onclick="{sort_fn}">{c}</th>' for c in columns)
    thead = f"<thead><tr>{headers}</tr></thead>"

    # Rows
    tbody_rows = []
    for row in rows:
        if isinstance(row, dict):
            cells = "".join(f"<td><span class=\"{cell.get('style', '')}\">{cell.get('text', '')}</span></td>" if isinstance(cell, dict) else f"<td>{cell}</td>" for cell in row.get("cells", []))
        else:
            cells = "".join(f"<td>{cell}</td>" for cell in row)
        tbody_rows.append(f"<tr>{cells}</tr>")
    tbody = f"<tbody>{chr(10).join(tbody_rows)}</tbody>"

    return f"""<div class="data-table-wrapper" id="{table_id}">
{search_html}
<div class="table-scroll">
<table class="data-table">
{thead}
{tbody}
</table>
</div>
</div>"""


def _render_form(sec):
    """Render a form with fields and submit button."""
    fields = sec.get("fields", [])
    submit_text = sec.get("submitText", "提交")

    field_html = []
    for f in fields:
        ftype = f.get("type", "text")
        label = f.get("label", "")
        name = f.get("name", "")
        placeholder = f.get("placeholder", "")
        required = "required" if f.get("required") else ""
        options = f.get("options", [])

        star = ' <span class="required">*</span>' if required else ''
        label_html = f'<label class="form-label">{label}{star}</label>'

        if ftype == "textarea":
            input_html = f'<textarea class="form-textarea" name="{name}" placeholder="{placeholder}" {required}></textarea>'
        elif ftype == "select":
            opts = "".join(f'<option value="{o.get("value", o)}">{o.get("label", o)}</option>' if isinstance(o, dict) else f'<option value="{o}">{o}</option>' for o in options)
            input_html = f'<select class="form-select" name="{name}" {required}><option value="">请选择...</option>{opts}</select>'
        elif ftype == "date":
            input_html = f'<input type="date" class="form-input" name="{name}" {required} />'
        elif ftype == "datetime":
            input_html = f'<input type="datetime-local" class="form-input" name="{name}" {required} />'
        elif ftype == "number":
            input_html = f'<input type="number" class="form-input" name="{name}" placeholder="{placeholder}" {required} />'
        elif ftype == "checkbox":
            input_html = f'<label class="form-check"><input type="checkbox" name="{name}" /> {placeholder}</label>'
        elif ftype == "radio":
            radio_opts = "".join(f'<label class="form-check"><input type="radio" name="{name}" value="{o.get("value", o)}" /> {o.get("label", o)}</label>' if isinstance(o, dict) else f'<label class="form-check"><input type="radio" name="{name}" value="{o}" /> {o}</label>' for o in options)
            input_html = f'<div class="radio-group">{radio_opts}</div>'
        else:
            input_html = f'<input type="text" class="form-input" name="{name}" placeholder="{placeholder}" {required} />'

        field_html.append(f"""<div class="form-group">
{label_html}
{input_html}
</div>""")

    title_html = f'<h3 class="form-title">{sec.get("title", "")}</h3>' if sec.get("title") else ""

    return f"""<div class="form-container">
{title_html}
<div class="form-fields">
{chr(10).join(field_html)}
</div>
<button class="btn btn-primary btn-submit" onclick="handleFormSubmit(this)">{submit_text}</button>
</div>"""


def _render_chart_area(sec):
    """Placeholder for chart area - uses SVG simple charts."""
    charts = sec.get("charts", [])
    if not charts:
        return '<div class="chart-area"><div class="chart-placeholder">图表区域</div></div>'

    chart_html = []
    for ch in charts:
        ctype = ch.get("type", "bar")
        ctitle = ch.get("title", "")
        cdata = ch.get("data", [])

        if ctype == "bar":
            bars = ""
            max_val = max((d.get("value", 0) for d in cdata), default=1)
            for d in cdata:
                pct = (d.get("value", 0) / max_val * 100) if max_val > 0 else 0
                bars += f"""<div class="bar-item">
  <span class="bar-label">{d.get("label", "")}</span>
  <div class="bar-track"><div class="bar-fill" style="width:{pct}%"></div></div>
  <span class="bar-value">{d.get("value", "")}</span>
</div>"""
            chart_html.append(f"""<div class="chart-card">
  <h4 class="chart-title">{ctitle}</h4>
  <div class="bar-chart">{bars}</div>
</div>""")

        elif ctype == "pie":
            # Simple CSS pie representation with colored segments.
            total = sum(d.get("value", 1) for d in cdata)
            pie_segments = ""
            legend = ""
            colors = ["#3b82f6", "#10b981", "#f59e0b", "#ef4444", "#8b5cf6", "#06b6d4", "#f97316", "#84cc16"]
            cum = 0
            for i, d in enumerate(cdata):
                pct = d.get("value", 0) / total
                color = d.get("color", colors[i % len(colors)])
                pie_segments += f'{pct * 100}% {color}'
                legend += f'<span class="pie-legend-item"><span class="pie-dot" style="background:{color}"></span> {d.get("label", "")} ({pct * 100:.0f}%)</span>'
                if i < len(cdata) - 1:
                    pie_segments += ", "
            chart_html.append(f"""<div class="chart-card">
  <h4 class="chart-title">{ctitle}</h4>
  <div class="pie-chart-container">
    <div class="pie-chart" style="--pie-parts:{pie_segments}"></div>
    <div class="pie-legend">{legend}</div>
  </div>
</div>""")

        elif ctype == "progress":
            for d in cdata:
                pct = d.get("value", 50)
                color = d.get("color", "#3b82f6")
                chart_html.append(f"""<div class="progress-row">
  <span class="progress-label">{d.get("label", "")}</span>
  <div class="progress-track"><div class="progress-fill" style="width:{pct}%;background:{color}"></div></div>
  <span class="progress-value">{pct}%</span>
</div>""")

    return f"""<div class="chart-area">
{chr(10).join(chart_html)}
</div>"""


def _render_timeline(sec):
    """Render a vertical timeline."""
    items = sec.get("items", [])
    timeline_items = []
    for item in items:
        timeline_items.append(f"""<div class="tl-item">
  <div class="tl-dot"></div>
  <div class="tl-content">
    <div class="tl-time">{item.get("time", "")}</div>
    <div class="tl-title">{item.get("title", "")}</div>
    <div class="tl-desc">{item.get("description", "")}</div>
    {_render_status_badge(item.get("status", ""))}
  </div>
</div>""")
    return f"""<div class="timeline">
{chr(10).join(timeline_items)}
</div>"""


def _render_tabs(sec):
    """Render tabbed content."""
    tabs = sec.get("tabs", [])
    if not tabs:
        return ""
    tab_headers = "".join(f'<button class="tab-btn {"active" if i == 0 else ""}" onclick="switchTab(this, \'{sec.get("id", "tabs_1")}\', {i})">{t.get("label", "")}</button>' for i, t in enumerate(tabs))
    tab_panels = "".join(f'<div class="tab-panel {"active" if i == 0 else ""}" data-tab="{i}">{t.get("content", "")}</div>' for i, t in enumerate(tabs))
    return f"""<div class="tabs-container" id="{sec.get("id", "tabs_1")}">
<div class="tab-header">{tab_headers}</div>
<div class="tab-body">{tab_panels}</div>
</div>"""


def _render_list(sec):
    """Render a simple list group."""
    items = sec.get("items", [])
    ordered = sec.get("ordered", False)
    tag = "ol" if ordered else "ul"
    li_items = "".join(f"<li>{item}</li>" for item in items)
    return f"""<{tag} class="content-list">
{li_items}
</{tag}>"""


def _render_grid_cards(sec):
    """Render grid of clickable cards."""
    cards = sec.get("cards", [])
    cols = sec.get("columns", 3)
    card_html = []
    for c in cards:
        badge = _render_status_badge(c.get("badge", "")) if c.get("badge") else ""
        card_html.append(f"""<div class="grid-card" onclick="{c.get("onclick", "")}">
  <div class="grid-card-header">
    <h4>{c.get("title", "")}</h4>
    {badge}
  </div>
  <p class="grid-card-desc">{c.get("description", "")}</p>
  <div class="grid-card-meta">{c.get("meta", "")}</div>
</div>""")
    return f"""<div class="grid-cards cols-{cols}">
{chr(10).join(card_html)}
</div>"""


def _render_status_badge(status):
    """Render a status/tag badge."""
    if not status:
        return ""
    cls_map = {
        "高危": "badge-danger", "严重": "badge-danger",
        "中危": "badge-warning", "中等": "badge-warning",
        "低危": "badge-info", "低": "badge-info",
        "进行中": "badge-info", "运行中": "badge-info", "active": "badge-info",
        "已完成": "badge-success", "成功": "badge-success", "done": "badge-success",
        "待处理": "badge-warning", "待确认": "badge-warning", "待审批": "badge-warning", "pending": "badge-warning",
        "失败": "badge-danger", "error": "badge-danger",
        "暂停": "badge-secondary", "paused": "badge-secondary",
    }
    cls = cls_map.get(str(status), "badge-secondary")
    return f'<span class="badge {cls}">{status}</span>'


def build_sidebar(config, pages):
    """Build sidebar nav HTML from config."""
    nav_items = []
    icon_map = {
        "dashboard": "D",
        "overview": "O",
        "shield": "S",
        "hunt": "H",
        "task": "T",
        "report": "R",
        "settings": "S",
        "user": "U",
        "data": "Data",
        "analysis": "A",
        "alert": "!",
        "threat": "A",
        "intel": "I",
        "search": "Q",
        "tools": "Tools",
        "help": "?",
        "export": "Export",
        "import": "Import",
    }

    for i, page in enumerate(pages):
        pid = page.get("id", f"page_{i}")
        label = page.get("label", page.get("title", f"页面{i+1}"))
        icon = icon_map.get(page.get("icon", ""), page.get("icon", "R"))

        # Check if it's a section header
        if page.get("section"):
            nav_items.append(f'<div class="nav-section">{label}</div>')
            continue

        nav_items.append(f'<a class="nav-item {"active" if i == 0 else ""}" data-page="{pid}" onclick="navigateTo(\'{pid}\')">{icon} <span>{label}</span></a>')

    return "\n".join(nav_items)


def assemble_html(config, template_id, template_info, template_files, pages):
    """Assemble final HTML from template + content."""
    scaffold = template_files.get("scaffold.html", "<!DOCTYPE html><html><head></head><body></body></html>")
    theme_css = template_files.get("theme.css", "")
    components_js = template_files.get("components.js", "")

    # Build all pages HTML
    pages_html = []
    for i, page in enumerate(pages):
        pid = page.get("id", f"page_{i}")
        page_title = page.get("title", "页面")
        page_content = generate_page_html(page, config)
        active = "active" if i == 0 else ""
        pages_html.append(f"""<div class="page {active}" id="page-{pid}">
  <div class="page-header">
    <h2 class="page-title">{page_title}</h2>
  </div>
  <div class="page-content">
    {page_content}
  </div>
</div>""")

    # Sidebar
    sidebar_html = build_sidebar(config, pages)

    # Project info
    project_name = config.get("projectName", "Demo")
    project_logo = config.get("logo", project_name[:2].upper())

    # Modals
    modals_html = """<div class="modal-overlay" id="modal-overlay" onclick="closeModal()">
  <div class="modal-content" id="modal-content" onclick="event.stopPropagation()">
    <div class="modal-header">
      <h3 id="modal-title">提示</h3>
      <button class="modal-close" onclick="closeModal()">&times;</button>
    </div>
    <div class="modal-body" id="modal-body"></div>
    <div class="modal-footer">
      <button class="btn btn-secondary" onclick="closeModal()">取消</button>
      <button class="btn btn-primary" id="modal-confirm" onclick="closeModal()">确认</button>
    </div>
  </div>
</div>
<div class="toast" id="toast"></div>"""

    # Inject content into scaffold
    html = scaffold

    # Replace template placeholders
    html = html.replace("{{PROJECT_NAME}}", project_name)
    html = html.replace("{{LOGO_TEXT}}", project_logo)
    html = html.replace("{{THEME_CSS}}", f"<style>\n{theme_css}\n</style>")
    html = html.replace("{{PAGES}}", "\n".join(pages_html))
    html = html.replace("{{SIDEBAR}}", sidebar_html)
    html = html.replace("{{MODALS}}", modals_html)
    html = html.replace("{{COMPONENTS_JS}}", f"<script>\n{components_js}\n</script>")

    # Add data for JS
    pages_json = json.dumps(pages, ensure_ascii=False)
    config_json = json.dumps(config, ensure_ascii=False)
    inject_script = f"""<script>
window.__DEMO_CONFIG__ = {config_json};
window.__DEMO_PAGES__ = {pages_json};
</script>"""

    html = html.replace("</head>", f"{inject_script}\n</head>")

    return html


def main():
    if len(sys.argv) < 2:
        print("Usage: python generate_demo.py <demo_config.json> [output_dir]", file=sys.stderr)
        sys.exit(1)

    config_path = Path(sys.argv[1])
    if not config_path.exists():
        print(f"Error: config file not found: {config_path}", file=sys.stderr)
        sys.exit(1)

    output_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else SCRIPT_DIR.parent / "outputs"
    output_dir.mkdir(parents=True, exist_ok=True)

    # Load config
    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)
    fail_if_errors(validate_config(config), "invalid demo config")

    # Load template index
    index = load_template_index()

    # Match template
    template_id, template_info = match_template(config, index)
    print(f"matched_template: {template_id}", file=sys.stderr)

    # Load template files
    template_files = load_template(template_id)
    fail_if_errors(validate_template_files(template_id, template_files), "invalid template files")

    # Get pages from config
    pages = config.get("pages", [])

    # Assemble
    html = assemble_html(config, template_id, template_info, template_files, pages)
    fail_if_errors(validate_output_html(html, pages), "invalid generated HTML")

    # Write output
    project_name = config.get("projectName", "Demo")
    safe_name = re.sub(r'[^\w\u4e00-\u9fff\-]', '', project_name)[:20]
    date_str = datetime.now().strftime("%Y%m%d")
    output_path = output_dir / f"演示_{safe_name}_{date_str}.html"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"output_path: {output_path}", file=sys.stderr)
    print(f"output_uri: {output_path.resolve().as_uri()}", file=sys.stderr)
    print(str(output_path))


if __name__ == "__main__":
    main()

