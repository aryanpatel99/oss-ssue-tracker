"""
HTML renderer for the issue tracker dashboard (index.html).

A single self-contained page: plain CSS (no framework or CDN script), the issue
data embedded as JSON, and a small vanilla-JS engine for search, filters,
sorting and paging. Light theme by default with a dark toggle.

Hierarchy, top to bottom: one big number (open issues), a quiet stat row, the
filter bar, then cards whose title is the heaviest text. Colour is reserved for
signal: source chips, "Good first issue", "New", and NST student activity.
"""

import html
import json
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

IST = timezone(timedelta(hours=5, minutes=30), name="IST")


def format_last_updated(timestamp: datetime | None = None) -> str:
    """Formats a timestamp as concise IST and UTC times for the page header."""
    utc_time = (timestamp or datetime.now(timezone.utc)).astimezone(timezone.utc)
    ist_time = utc_time.astimezone(IST).strftime("%I:%M %p").lstrip("0")
    utc_display = utc_time.strftime("%I:%M %p").lstrip("0")
    return f"{ist_time} IST · {utc_display} UTC"


def _created_at_key(issue: Dict[str, Any]) -> datetime:
    try:
        value = (issue.get("created_at") or "").replace("Z", "+00:00")
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except (TypeError, ValueError, OverflowError):
        return datetime.min.replace(tzinfo=timezone.utc)


def _embed_json(issues: List[Dict[str, Any]]) -> str:
    # Escape <, > and & so an issue title like "</script>" cannot close the
    # data tag and inject HTML; JSON.parse decodes these escapes unchanged.
    return (
        json.dumps(sorted(issues, key=_created_at_key, reverse=True), ensure_ascii=False)
        .replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
    )


# (data-source value, button label, CSS colour token)
SOURCES = [
    ("ALL", "All", ""),
    ("CNCF", "CNCF", "cncf"),
    ("ASWF", "ASWF", "aswf"),
    ("LFX", "LFX", "lfx"),
    ("GSOC", "GSoC", "gsoc"),
    ("NST", "NST orgs", "nst"),
    ("STARTUP", "Startups", "startup"),
]


def _source_buttons() -> str:
    out = []
    for value, label, token in SOURCES:
        dot = f'<span class="dot dot-{token}"></span>' if token else ""
        pressed = "true" if value == "ALL" else "false"
        out.append(
            f'<button type="button" class="seg-btn" data-source="{value}" aria-pressed="{pressed}">'
            f'{dot}{label}<span class="seg-count" id="count-{value.lower()}">0</span></button>'
        )
    return "\n          ".join(out)


def generate_html_page(issues: List[Dict[str, Any]], last_updated: str = "") -> str:
    """Generates a complete standalone index.html page with embedded issues JSON."""
    if not last_updated:
        last_updated = format_last_updated()
    return (
        PAGE_TEMPLATE
        .replace("__SOURCE_BUTTONS__", _source_buttons())
        .replace("__LAST_UPDATED__", html.escape(last_updated))
        .replace("__ISSUES_JSON__", _embed_json(issues))
    )


PAGE_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Open Source Issue Tracker</title>
  <meta name="description" content="Open, unassigned beginner-friendly issues with no linked pull request, across CNCF, ASWF, LFX Mentorship, GSoC organisations, NST Opensource Tracker orgs and open-source startups.">
  <link rel="icon" type="image/svg+xml" href="favicon.svg">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500&display=swap" rel="stylesheet">
  <script>
    // Apply a saved dark-mode choice before first paint (light is the default).
    try { if (localStorage.getItem('theme') === 'dark') document.documentElement.dataset.theme = 'dark'; } catch (e) {}
  </script>
  <style>
    :root, :root[data-theme="light"] {
      --bg: #f5f6f8;
      --surface: #ffffff;
      --surface-2: #f1f3f6;
      --line: #e3e6eb;
      --line-strong: #cfd4dc;
      --ink: #0f172a;
      --ink-2: #475569;
      --ink-3: #8a94a6;
      --accent: #2563eb;
      --accent-soft: #e8efff;
      --accent-ink: #1d4ed8;
      --good: #15803d;
      --good-soft: #dcfce7;
      --help: #1d4ed8;
      --help-soft: #e0eaff;
      --new: #c2410c;
      --new-soft: #ffedd5;
      --nst: #0f766e;
      --nst-soft: #ccfbf1;
      --cncf: #0284c7;
      --aswf: #059669;
      --lfx: #7c3aed;
      --gsoc: #d97706;
      --startup: #db2777;
      --shadow: 0 1px 2px rgba(15, 23, 42, 0.04), 0 1px 3px rgba(15, 23, 42, 0.06);
      --shadow-hover: 0 4px 10px rgba(15, 23, 42, 0.06), 0 12px 28px rgba(15, 23, 42, 0.08);
      color-scheme: light;
    }
    :root[data-theme="dark"] {
      --bg: #0b0f17;
      --surface: #131925;
      --surface-2: #1a2130;
      --line: #232c3d;
      --line-strong: #33405a;
      --ink: #eef2f8;
      --ink-2: #a6b0c3;
      --ink-3: #6b778d;
      --accent: #6b9cff;
      --accent-soft: #1b2a4a;
      --accent-ink: #9dbcff;
      --good: #4ade80;
      --good-soft: #12331f;
      --help: #93b4ff;
      --help-soft: #1a2747;
      --new: #fb923c;
      --new-soft: #3a2212;
      --nst: #2dd4bf;
      --nst-soft: #0e3330;
      --cncf: #38bdf8;
      --aswf: #34d399;
      --lfx: #a78bfa;
      --gsoc: #fbbf24;
      --startup: #f472b6;
      --shadow: 0 0 0 1px rgba(255, 255, 255, 0.02);
      --shadow-hover: 0 8px 24px rgba(0, 0, 0, 0.45);
      color-scheme: dark;
    }

    *, *::before, *::after { box-sizing: border-box; }
    html { -webkit-text-size-adjust: 100%; }
    body {
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font: 14px/1.5 Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
      -webkit-font-smoothing: antialiased;
    }
    a { color: inherit; text-decoration: none; }
    button, input, select { font: inherit; color: inherit; }
    [hidden] { display: none !important; }
    .mono { font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace; font-variant-numeric: tabular-nums; }
    .wrap { max-width: 1240px; margin: 0 auto; padding: 0 24px; }
    .icon { width: 16px; height: 16px; flex: none; }

    /* Top bar */
    .topbar { border-bottom: 1px solid var(--line); background: var(--surface); }
    .topbar .wrap { display: flex; align-items: center; justify-content: space-between; gap: 12px; height: 56px; }
    .brand { display: flex; align-items: center; gap: 10px; font-weight: 600; font-size: 15px; letter-spacing: -0.01em; }
    .brand img { width: 24px; height: 24px; }
    .top-actions { display: flex; align-items: center; gap: 8px; }
    .icon-btn {
      display: inline-flex; align-items: center; justify-content: center; gap: 6px;
      height: 34px; padding: 0 12px; border-radius: 8px;
      border: 1px solid var(--line); background: var(--surface); color: var(--ink-2);
      font-size: 13px; font-weight: 500; cursor: pointer;
      transition: background-color .15s, color .15s, border-color .15s;
    }
    .icon-btn:hover { background: var(--surface-2); color: var(--ink); border-color: var(--line-strong); }
    .icon-btn.square { width: 34px; padding: 0; }
    .theme-dark-icon { display: none; }
    :root[data-theme="dark"] .theme-dark-icon { display: block; }
    :root[data-theme="dark"] .theme-light-icon { display: none; }

    /* Hero */
    .hero { padding: 32px 0 20px; }
    .hero-row { display: flex; align-items: flex-end; justify-content: space-between; gap: 24px; flex-wrap: wrap; }
    .hero-kicker { margin: 0 0 6px; color: var(--ink-2); font-size: 13px; font-weight: 500; }
    .hero-number { display: flex; align-items: baseline; gap: 12px; margin: 0; flex-wrap: wrap; }
    .hero-number strong { font-size: 52px; line-height: 1; font-weight: 700; letter-spacing: -0.03em; font-variant-numeric: tabular-nums; }
    .hero-number span { font-size: 18px; font-weight: 500; color: var(--ink-2); }
    .hero-sub { margin: 10px 0 0; color: var(--ink-2); max-width: 620px; }
    .stats { display: flex; gap: 8px; flex-wrap: wrap; }
    .stat {
      display: flex; flex-direction: column; gap: 2px; min-width: 128px;
      padding: 10px 14px; border-radius: 10px; background: var(--surface);
      border: 1px solid var(--line); box-shadow: var(--shadow); cursor: pointer; text-align: left;
      transition: border-color .15s, background-color .15s;
    }
    .stat:hover { border-color: var(--line-strong); }
    .stat[aria-pressed="true"] { border-color: currentColor; box-shadow: 0 0 0 1px currentColor; }
    .stat b { font-size: 22px; font-weight: 700; font-variant-numeric: tabular-nums; line-height: 1.2; }
    .stat small { font-size: 12px; color: var(--ink-2); font-weight: 500; }
    .stat.new { color: var(--new); }
    .stat.good { color: var(--good); }
    .stat.nst { color: var(--nst); }

    /* Sticky filter bar */
    .filters {
      position: sticky; top: 0; z-index: 20;
      background: color-mix(in srgb, var(--bg) 88%, transparent);
      backdrop-filter: saturate(1.4) blur(10px); -webkit-backdrop-filter: saturate(1.4) blur(10px);
      border-bottom: 1px solid var(--line);
    }
    .filters .wrap { display: flex; flex-direction: column; gap: 10px; padding-top: 12px; padding-bottom: 12px; }
    .filter-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
    .seg {
      display: flex; gap: 2px; padding: 3px; border-radius: 10px;
      background: var(--surface-2); border: 1px solid var(--line);
      overflow-x: auto; scrollbar-width: none; max-width: 100%;
    }
    .seg::-webkit-scrollbar { display: none; }
    .seg-btn {
      display: inline-flex; align-items: center; gap: 6px; flex: none;
      height: 30px; padding: 0 10px; border: 0; border-radius: 7px;
      background: transparent; color: var(--ink-2); font-size: 13px; font-weight: 500; cursor: pointer;
      transition: background-color .15s, color .15s, box-shadow .15s;
    }
    .seg-btn:hover { color: var(--ink); }
    .seg-btn[aria-pressed="true"] { background: var(--surface); color: var(--ink); box-shadow: var(--shadow), 0 0 0 1px var(--line); }
    .seg-count { font-size: 11px; color: var(--ink-3); font-variant-numeric: tabular-nums; }
    .seg-btn[aria-pressed="true"] .seg-count { color: var(--ink-2); }
    .dot { width: 7px; height: 7px; border-radius: 50%; flex: none; }
    .dot-cncf { background: var(--cncf); } .dot-aswf { background: var(--aswf); } .dot-lfx { background: var(--lfx); }
    .dot-gsoc { background: var(--gsoc); } .dot-nst { background: var(--nst); } .dot-startup { background: var(--startup); }

    .search { position: relative; flex: 1 1 260px; min-width: 200px; }
    .search .icon { position: absolute; left: 11px; top: 50%; transform: translateY(-50%); color: var(--ink-3); pointer-events: none; }
    .search input {
      width: 100%; height: 36px; padding: 0 34px; border-radius: 9px;
      border: 1px solid var(--line); background: var(--surface); outline: none; font-size: 13px;
      transition: border-color .15s, box-shadow .15s;
    }
    .search input::-webkit-search-cancel-button { display: none; }
    .search input::placeholder { color: var(--ink-3); }
    .search input:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
    .search .clear {
      position: absolute; right: 6px; top: 50%; transform: translateY(-50%);
      width: 24px; height: 24px; border: 0; border-radius: 6px; background: transparent; color: var(--ink-3); cursor: pointer; display: none;
    }
    .search .clear:hover { background: var(--surface-2); color: var(--ink); }
    .chip-toggle {
      display: inline-flex; align-items: center; gap: 6px; height: 32px; padding: 0 12px;
      border-radius: 999px; border: 1px solid var(--line); background: var(--surface);
      color: var(--ink-2); font-size: 13px; font-weight: 500; cursor: pointer;
      transition: background-color .15s, color .15s, border-color .15s;
    }
    .chip-toggle:hover { border-color: var(--line-strong); color: var(--ink); }
    .chip-toggle[aria-pressed="true"] { color: var(--accent-ink); background: var(--accent-soft); border-color: transparent; }
    .chip-toggle[data-toggle="new"][aria-pressed="true"] { color: var(--new); background: var(--new-soft); }
    .chip-toggle[data-toggle="good"][aria-pressed="true"] { color: var(--good); background: var(--good-soft); }
    .chip-toggle[data-toggle="nst"][aria-pressed="true"] { color: var(--nst); background: var(--nst-soft); }
    .select {
      height: 32px; padding: 0 28px 0 10px; border-radius: 8px; border: 1px solid var(--line);
      background: var(--surface) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 24 24' fill='none' stroke='%238a94a6' stroke-width='2.5' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E") no-repeat right 9px center;
      appearance: none; -webkit-appearance: none; font-size: 13px; color: var(--ink-2); cursor: pointer;
    }
    .select:hover { border-color: var(--line-strong); }
    .spacer { flex: 1; }

    /* Results */
    .results-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 16px 0 12px; color: var(--ink-2); font-size: 13px; }
    .results-head strong { color: var(--ink); font-variant-numeric: tabular-nums; }
    .link-btn { border: 0; background: none; color: var(--accent); font-size: 13px; font-weight: 500; cursor: pointer; padding: 0; }
    .link-btn:hover { text-decoration: underline; }
    .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(340px, 100%), 1fr)); gap: 12px; }

    .card {
      min-width: 0;
      position: relative; display: flex; flex-direction: column; gap: 10px;
      padding: 14px 16px; border-radius: 12px; background: var(--surface);
      border: 1px solid var(--line); box-shadow: var(--shadow);
      transition: box-shadow .18s, border-color .18s, transform .18s;
    }
    .card:hover { box-shadow: var(--shadow-hover); border-color: var(--line-strong); transform: translateY(-1px); }
    .card-top { display: flex; align-items: center; gap: 8px; min-width: 0; font-size: 12px; color: var(--ink-2); }
    .src {
      display: inline-flex; align-items: center; gap: 5px; flex: none;
      height: 22px; padding: 0 8px; border-radius: 6px; font-size: 11.5px; font-weight: 600;
      background: var(--surface-2); color: var(--ink-2);
    }
    .repo { position: relative; z-index: 1; display: inline-flex; align-items: center; gap: 6px; min-width: 0; color: var(--ink-2); font-weight: 500; }
    .repo:hover { color: var(--ink); text-decoration: underline; }
    .repo img { width: 16px; height: 16px; border-radius: 4px; flex: none; background: var(--surface-2); }
    .repo span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .time { margin-left: auto; flex: none; color: var(--ink-3); font-size: 12px; }
    .badge-new {
      flex: none; height: 20px; padding: 0 7px; display: inline-flex; align-items: center;
      border-radius: 6px; background: var(--new-soft); color: var(--new); font-size: 11px; font-weight: 700; letter-spacing: .02em;
    }
    .title { font-size: 15px; line-height: 1.4; font-weight: 600; letter-spacing: -0.01em; color: var(--ink);
      display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; overflow-wrap: anywhere; }
    .title::after { content: ""; position: absolute; inset: 0; border-radius: 12px; }
    .card:hover .title { color: var(--accent); }
    .title .num { color: var(--ink-3); font-weight: 500; margin-right: 4px; }
    .labels { display: flex; gap: 6px; flex-wrap: wrap; min-height: 22px; }
    .label {
      display: inline-flex; align-items: center; height: 22px; padding: 0 8px; border-radius: 6px;
      font-size: 12px; font-weight: 500; background: var(--surface-2); color: var(--ink-2);
      max-width: 180px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
    }
    .label.good { background: var(--good-soft); color: var(--good); font-weight: 600; }
    .label.help { background: var(--help-soft); color: var(--help); font-weight: 600; }
    .label.more { background: transparent; color: var(--ink-3); padding: 0 2px; }
    .card-foot { display: flex; align-items: center; gap: 14px; margin-top: auto; padding-top: 10px; border-top: 1px solid var(--line); font-size: 12px; color: var(--ink-2); }
    .meta { display: inline-flex; align-items: center; gap: 5px; white-space: nowrap; }
    .meta .icon { width: 14px; height: 14px; color: var(--ink-3); }
    .meta.hot { color: var(--ink); font-weight: 600; }
    .meta.nst { margin-left: auto; color: var(--nst); font-weight: 600; }
    .meta.nst .icon { color: var(--nst); }

    .empty { display: none; padding: 56px 16px; text-align: center; border: 1px dashed var(--line-strong); border-radius: 14px; color: var(--ink-2); }
    .empty b { display: block; color: var(--ink); font-size: 15px; margin-bottom: 4px; }
    .more-wrap { display: flex; justify-content: center; padding: 20px 0 8px; }
    .more-wrap .icon-btn { height: 38px; padding: 0 18px; }

    footer { margin-top: 40px; border-top: 1px solid var(--line); color: var(--ink-3); font-size: 12px; }
    footer .wrap { display: flex; justify-content: space-between; gap: 12px; flex-wrap: wrap; padding-top: 18px; padding-bottom: 24px; }

    :focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
    @media (max-width: 640px) {
      .wrap { padding: 0 16px; }
      .hero { padding: 22px 0 14px; }
      .hero-number strong { font-size: 40px; }
      .hero-number span { font-size: 16px; }
      .stats { width: 100%; display: grid; grid-template-columns: repeat(3, 1fr); }
      .stat { min-width: 0; padding: 8px 10px; }
      .stat b { font-size: 18px; }
      .grid { grid-template-columns: minmax(0, 1fr); }
      .filters { position: static; }
      .gh-label { display: none; }
      .filter-row.toggles { flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; margin: 0 -16px; padding: 0 16px; }
      .filter-row.toggles::-webkit-scrollbar { display: none; }
      .filter-row.toggles > * { flex: none; }
      .filter-row.toggles .spacer { display: none; }
    }
    @media (prefers-reduced-motion: reduce) { * { transition: none !important; } }
  </style>
</head>
<body>
  <header class="topbar">
    <div class="wrap">
      <div class="brand"><img src="favicon.svg" alt="" width="24" height="24">Open Source Issue Tracker</div>
      <div class="top-actions">
        <button type="button" class="icon-btn square" id="theme-toggle" aria-label="Toggle dark mode" title="Toggle dark mode">
          <svg class="icon theme-light-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>
          <svg class="icon theme-dark-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2m-7.07-2.93 1.41-1.41m11.32-11.32 1.41-1.41M2 12h2m16 0h2M4.93 4.93l1.41 1.41m11.32 11.32 1.41 1.41"/></svg>
        </button>
        <a class="icon-btn" href="https://github.com/aryanpatel99/oss-ssue-tracker" target="_blank" rel="noreferrer">
          <svg class="icon" viewBox="0 0 24 24" fill="currentColor"><path d="M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12"/></svg>
          <span class="gh-label">GitHub</span>
        </a>
      </div>
    </div>
  </header>

  <section class="hero">
    <div class="wrap hero-row">
      <div>
        <p class="hero-kicker">Unassigned · no linked pull request · still open</p>
        <p class="hero-number"><strong id="total-count">0</strong><span>issues you can pick up</span></p>
        <p class="hero-sub">From CNCF, ASWF, LFX Mentorship, GSoC organisations, orgs where NST students contribute, and open-source startups.</p>
      </div>
      <div class="stats">
        <button type="button" class="stat new" data-stat="new" aria-pressed="false"><b id="stat-new">0</b><small>New in 24h</small></button>
        <button type="button" class="stat good" data-stat="good" aria-pressed="false"><b id="stat-good">0</b><small>Good first issues</small></button>
        <button type="button" class="stat nst" data-stat="nst" aria-pressed="false"><b id="stat-nst">0</b><small>NST students active</small></button>
      </div>
    </div>
  </section>

  <div class="filters">
    <div class="wrap">
      <div class="filter-row">
        <div class="seg" role="group" aria-label="Source">
          __SOURCE_BUTTONS__
        </div>
        <label class="search">
          <svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
          <input id="search-input" type="search" placeholder="Search title, repo, label or language" autocomplete="off" aria-label="Search issues">
          <button type="button" class="clear" id="clear-search" aria-label="Clear search">&#x2715;</button>
        </label>
      </div>
      <div class="filter-row toggles">
        <button type="button" class="chip-toggle" data-toggle="new" aria-pressed="false">New in 24h</button>
        <button type="button" class="chip-toggle" data-toggle="good" aria-pressed="false">Good first issue</button>
        <button type="button" class="chip-toggle" data-toggle="help" aria-pressed="false">Help wanted</button>
        <button type="button" class="chip-toggle" data-toggle="nst" aria-pressed="false">NST students active</button>
        <span class="spacer"></span>
        <select class="select" id="language-select" aria-label="Language"><option value="">All languages</option></select>
        <select class="select" id="sort-select" aria-label="Sort">
          <option value="newest">Newest first</option>
          <option value="discussed">Most discussed</option>
          <option value="quiet">Fewest comments</option>
          <option value="nst">Most NST students</option>
        </select>
      </div>
    </div>
  </div>

  <main class="wrap">
    <div class="results-head">
      <span>Showing <strong id="visible-count">0</strong> <span id="active-filter-label">from all sources</span></span>
      <button type="button" class="link-btn" id="reset-filters" hidden>Clear filters</button>
    </div>
    <div class="grid" id="cards-container"></div>
    <div class="empty" id="empty-state"><b>No issues match these filters</b>Try another source, or clear the search.</div>
    <div class="more-wrap" id="more-wrap" hidden><button type="button" class="icon-btn" id="show-more">Show more</button></div>
  </main>

  <footer>
    <div class="wrap">
      <span>Data from Clotributor, the GitHub Search API, LFX Mentorship and the NST Opensource Tracker.</span>
      <span>Updated <span class="mono">__LAST_UPDATED__</span> · refreshed by GitHub Actions</span>
    </div>
  </footer>

  <script id="issues-data" type="application/json">__ISSUES_JSON__</script>
  <script>
  (function () {
    'use strict';
    var PAGE = 60;
    var DAY = 864e5;
    var NOW = Date.now();
    var SOURCE_NAMES = { CNCF: 'CNCF', ASWF: 'ASWF', LFX: 'LFX', GSOC: 'GSoC', NST: 'NST org', STARTUP: 'Startup' };
    var SOURCE_TOKENS = { CNCF: 'cncf', ASWF: 'aswf', LFX: 'lfx', GSOC: 'gsoc', NST: 'nst', STARTUP: 'startup' };
    var GOOD = /good[\s-]*first|beginner|starter|easy|newcomer|first[\s-]*timers?/i;
    var HELP = /help[\s-]*wanted|up[\s-]*for[\s-]*grabs/i;

    var issues = [];
    try { issues = JSON.parse(document.getElementById('issues-data').textContent || '[]'); } catch (e) { issues = []; }

    issues.forEach(function (it) {
      it._src = String(it.source || 'STARTUP').toUpperCase();
      // Drop labels that only differ by spacing/punctuation ("good first issue" vs "good-first-issue").
      var seenLabel = {};
      it._labels = (Array.isArray(it.labels) ? it.labels.map(String) : []).filter(function (l) {
        var k = l.toLowerCase().replace(/[^a-z0-9]/g, '');
        if (!k || seenLabel[k]) return false; seenLabel[k] = true; return true;
      });
      it._time = Date.parse(it.created_at || '') || 0;
      it._new = it._time > 0 && NOW - it._time < DAY;
      it._good = it._labels.some(function (l) { return GOOD.test(l); });
      it._help = it._labels.some(function (l) { return HELP.test(l); });
      it._nst = Number(it.nst_contributors) || 0;
      it._lang = String(it.language || '').split('/')[0].trim();
      it._text = [it.title, it.repo, it.language, it.number, it.company].concat(it._labels).join(' ').toLowerCase();
    });

    var $ = function (id) { return document.getElementById(id); };
    var state = { source: 'ALL', q: '', toggles: {}, lang: '', sort: 'newest', shown: PAGE };

    function esc(s) {
      return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
        return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
      });
    }
    function ago(t) {
      if (!t) return '';
      var m = Math.max(0, Math.round((NOW - t) / 6e4));
      if (m < 60) return m + 'm ago';
      var h = Math.round(m / 60); if (h < 24) return h + 'h ago';
      var d = Math.round(h / 24); if (d < 30) return d + 'd ago';
      return Math.round(d / 30) + 'mo ago';
    }
    var ICON_COMMENT = '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12Z"/></svg>';
    var ICON_CODE = '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m16 18 6-6-6-6M8 6l-6 6 6 6"/></svg>';
    var ICON_PEOPLE = '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/></svg>';

    // Counts and stats
    var counts = { ALL: issues.length };
    issues.forEach(function (it) { counts[it._src] = (counts[it._src] || 0) + 1; });
    Object.keys(SOURCE_NAMES).concat('ALL').forEach(function (k) {
      var el = $('count-' + k.toLowerCase()); if (el) el.textContent = counts[k] || 0;
    });
    document.querySelectorAll('.seg-btn').forEach(function (b) {
      var k = b.dataset.source; if (k !== 'ALL' && !counts[k]) b.hidden = true;
    });
    $('total-count').textContent = issues.length.toLocaleString();
    $('stat-new').textContent = issues.filter(function (i) { return i._new; }).length;
    $('stat-good').textContent = issues.filter(function (i) { return i._good; }).length;
    $('stat-nst').textContent = issues.filter(function (i) { return i._nst > 0; }).length;

    // Language options, most common first
    var langCount = {};
    issues.forEach(function (it) { if (it._lang && it._lang !== 'Multi' && it._lang !== 'Unknown') langCount[it._lang] = (langCount[it._lang] || 0) + 1; });
    Object.keys(langCount).sort(function (a, b) { return langCount[b] - langCount[a]; }).slice(0, 25).forEach(function (l) {
      var o = document.createElement('option'); o.value = l; o.textContent = l + ' (' + langCount[l] + ')'; $('language-select').appendChild(o);
    });

    function rank(l) { return GOOD.test(l) ? 0 : HELP.test(l) ? 1 : 2; }

    function card(it) {
      var src = it._src, token = SOURCE_TOKENS[src] || 'startup';
      var repo = it.repo || '';
      var owner = repo.split('/')[0];
      var url = it.url || ('https://github.com/' + repo + '/issues/' + it.number);
      var labels = it._labels.slice().sort(function (a, b) { return rank(a) - rank(b); });
      var shown = labels.slice(0, 3).map(function (l) {
        var cls = ['good', 'help', ''][rank(l)];
        return '<span class="label ' + cls + '" title="' + esc(l) + '">' + esc(l) + '</span>';
      }).join('');
      if (labels.length > 3) shown += '<span class="label more">+' + (labels.length - 3) + '</span>';
      var comments = Number(it.comments) || 0;
      return '<article class="card">' +
        '<div class="card-top">' +
          '<span class="src"><span class="dot dot-' + token + '"></span>' + esc(SOURCE_NAMES[src] || src) + '</span>' +
          '<a class="repo" href="https://github.com/' + esc(repo) + '" target="_blank" rel="noreferrer">' +
            (owner ? '<img src="https://github.com/' + esc(owner) + '.png?size=32" alt="" loading="lazy" onerror="this.style.visibility=\'hidden\'">' : '') +
            '<span>' + esc(repo) + '</span></a>' +
          (it._new ? '<span class="badge-new">NEW</span>' : '') +
          '<time class="time" datetime="' + esc(it.created_at || '') + '">' + ago(it._time) + '</time>' +
        '</div>' +
        '<a class="title" href="' + esc(url) + '" target="_blank" rel="noreferrer"><span class="num">#' + esc(it.number) + '</span>' + esc(it.title) + '</a>' +
        '<div class="labels">' + shown + '</div>' +
        '<div class="card-foot">' +
          (it._lang && it._lang !== 'Multi' && it._lang !== 'Unknown' ? '<span class="meta">' + ICON_CODE + esc(it._lang) + '</span>' : '') +
          '<span class="meta' + (comments >= 3 ? ' hot' : '') + '" title="' + comments + ' comments">' + ICON_COMMENT + comments + '</span>' +
          (it._nst ? '<span class="meta nst" title="NST students with merged PRs in this org">' + ICON_PEOPLE + it._nst + ' NST student' + (it._nst === 1 ? '' : 's') + '</span>' : '') +
        '</div>' +
      '</article>';
    }

    function filtered() {
      var q = state.q.trim().toLowerCase(), t = state.toggles;
      var out = issues.filter(function (it) {
        if (state.source !== 'ALL' && it._src !== state.source) return false;
        if (t.new && !it._new) return false;
        if (t.good && !it._good) return false;
        if (t.help && !it._help) return false;
        if (t.nst && !it._nst) return false;
        if (state.lang && it._lang !== state.lang) return false;
        if (q && it._text.indexOf(q) === -1) return false;
        return true;
      });
      var by = {
        newest: function (a, b) { return b._time - a._time; },
        discussed: function (a, b) { return (b.comments || 0) - (a.comments || 0) || b._time - a._time; },
        quiet: function (a, b) { return (a.comments || 0) - (b.comments || 0) || b._time - a._time; },
        nst: function (a, b) { return b._nst - a._nst || b._time - a._time; }
      }[state.sort];
      return out.sort(by);
    }

    function render() {
      var list = filtered();
      var page = list.slice(0, state.shown);
      $('cards-container').innerHTML = page.map(card).join('');
      $('visible-count').textContent = list.length.toLocaleString();
      $('empty-state').style.display = list.length ? 'none' : 'block';
      $('more-wrap').hidden = list.length <= state.shown;
      $('show-more').textContent = 'Show more (' + (list.length - page.length) + ' left)';

      var parts = [];
      if (state.source !== 'ALL') parts.push(SOURCE_NAMES[state.source] || state.source);
      var names = { new: 'new in 24h', good: 'good first issue', help: 'help wanted', nst: 'NST students active' };
      Object.keys(state.toggles).forEach(function (k) { if (state.toggles[k]) parts.push(names[k]); });
      if (state.lang) parts.push(state.lang);
      if (state.q.trim()) parts.push('"' + state.q.trim() + '"');
      $('active-filter-label').textContent = parts.length ? '· ' + parts.join(' · ') : 'from all sources';
      $('reset-filters').hidden = !parts.length;
      document.querySelectorAll('.stat').forEach(function (s) { s.setAttribute('aria-pressed', state.toggles[s.dataset.stat] ? 'true' : 'false'); });
      document.querySelectorAll('.chip-toggle').forEach(function (c) { c.setAttribute('aria-pressed', state.toggles[c.dataset.toggle] ? 'true' : 'false'); });
    }

    function update(fn) { fn(); state.shown = PAGE; render(); }

    document.querySelectorAll('.seg-btn').forEach(function (b) {
      b.addEventListener('click', function () {
        update(function () { state.source = b.dataset.source; });
        document.querySelectorAll('.seg-btn').forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
      });
    });
    function toggle(key) { update(function () { state.toggles[key] = !state.toggles[key]; }); }
    document.querySelectorAll('.chip-toggle').forEach(function (c) { c.addEventListener('click', function () { toggle(c.dataset.toggle); }); });
    document.querySelectorAll('.stat').forEach(function (s) { s.addEventListener('click', function () { toggle(s.dataset.stat); }); });
    $('search-input').addEventListener('input', function (e) {
      $('clear-search').style.display = e.target.value ? 'block' : 'none';
      update(function () { state.q = e.target.value; });
    });
    $('clear-search').addEventListener('click', function () {
      $('search-input').value = ''; $('clear-search').style.display = 'none';
      update(function () { state.q = ''; }); $('search-input').focus();
    });
    $('language-select').addEventListener('change', function (e) { update(function () { state.lang = e.target.value; }); });
    $('sort-select').addEventListener('change', function (e) { update(function () { state.sort = e.target.value; }); });
    $('show-more').addEventListener('click', function () { state.shown += PAGE; render(); });
    $('reset-filters').addEventListener('click', function () {
      update(function () { state.source = 'ALL'; state.q = ''; state.toggles = {}; state.lang = ''; });
      $('search-input').value = ''; $('clear-search').style.display = 'none'; $('language-select').value = '';
      document.querySelectorAll('.seg-btn').forEach(function (x) { x.setAttribute('aria-pressed', x.dataset.source === 'ALL' ? 'true' : 'false'); });
    });
    $('theme-toggle').addEventListener('click', function () {
      var dark = document.documentElement.dataset.theme !== 'dark';
      document.documentElement.dataset.theme = dark ? 'dark' : 'light';
      try { localStorage.setItem('theme', dark ? 'dark' : 'light'); } catch (e) {}
    });

    render();
  })();
  </script>
</body>
</html>
"""
