"""
HTML Renderer for CNCF & OSS Startup Issues.
Produces a minimal, high-performance dark theme page polished with the better-ui skill:
- Concentric border radius math across nested surfaces
- Layered transparent shadows & depth rings instead of harsh borders
- Tactile scale(0.96) press feedback on buttons
- Optical alignment on icon + text elements
- 1px neutral image outlines on avatars (dark mode white/10)
- Optical icon stroke weight matched to adjacent typography
- Staggered entry animation with reduced-motion support
- Precise transitions on exact changing properties
"""

import json
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any


IST = timezone(timedelta(hours=5, minutes=30), name="IST")


def format_last_updated(timestamp: datetime | None = None) -> str:
    """Formats a timestamp as concise IST and UTC times for the page header."""
    utc_time = (timestamp or datetime.now(timezone.utc)).astimezone(timezone.utc)
    ist_time = utc_time.astimezone(IST).strftime("%I:%M %p").lstrip("0")
    utc_display = utc_time.strftime("%I:%M %p").lstrip("0")
    return f"{ist_time} IST · {utc_display} UTC"


def generate_html_page(issues: List[Dict[str, Any]], last_updated: str = "") -> str:
    """Generates a complete standalone index.html page with embedded issues JSON."""
    if not last_updated:
        last_updated = format_last_updated()

    def created_at_key(issue: Dict[str, Any]) -> datetime:
        try:
            value = (issue.get("created_at") or "").replace("Z", "+00:00")
            parsed = datetime.fromisoformat(value)
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            return parsed.astimezone(timezone.utc)
        except (TypeError, ValueError, OverflowError):
            return datetime.min.replace(tzinfo=timezone.utc)

    # Escape <, > and & so an issue title like "</script>" cannot close the
    # data tag and inject HTML; JSON.parse decodes these escapes unchanged.
    json_data = (
        json.dumps(sorted(issues, key=created_at_key, reverse=True), ensure_ascii=False)
        .replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
    )

    return f"""<!DOCTYPE html>
<html lang="en" class="dark">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>CNCF, ASWF, GSoC &amp; Open Source Startup Issue Tracker</title>
  <meta name="description" content="Tracks CNCF, ASWF, GSoC organizations, LFX Mentorship, and high-growth YC open-source startups for open issues with active discussions, unassigned status, and no open pull requests.">
  <link rel="icon" type="image/svg+xml" href="favicon.svg">
  
  <!-- Fonts: Geist, Geist Mono, and Inter -->
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Geist+Mono:wght@400;500;600&family=Geist:wght@300;400;500;600;700&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
  
  <!-- Tailwind CSS CDN -->
  <script src="https://cdn.tailwindcss.com"></script>
  <script>
    tailwind.config = {{
      darkMode: 'class',
      theme: {{
        extend: {{
          fontFamily: {{
            sans: ['Geist', 'Inter', '-apple-system', 'BlinkMacSystemFont', 'system-ui', 'sans-serif'],
            mono: ['"Geist Mono"', 'ui-monospace', 'monospace'],
          }},
          colors: {{
            gray: {{
              750: '#263342',
              800: '#1f2937',
              850: '#17202e',
              900: '#111827',
              950: '#0b0f17',
            }}
          }},
          letterSpacing: {{
            tighter: '-0.04em',
            tight: '-0.025em',
          }}
        }}
      }}
    }}
  </script>
  
  <style>
    :root {{
      --font-sans: 'Geist', 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
      --font-mono: 'Geist Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    }}
    body {{
      font-family: var(--font-sans);
      letter-spacing: -0.025em;
      background-color: #0b0f17;
      color: #ffffff;
      -webkit-font-smoothing: antialiased;
      -moz-osx-font-smoothing: grayscale;
    }}
    h1, h2, h3, h4, p, a, span, button, input, time {{
      letter-spacing: -0.025em;
    }}
    ::-webkit-scrollbar {{
      width: 6px;
      height: 6px;
    }}
    ::-webkit-scrollbar-track {{
      background: #0b0f17;
    }}
    ::-webkit-scrollbar-thumb {{
      background: #283141;
      border-radius: 3px;
    }}
    ::-webkit-scrollbar-thumb:hover {{
      background: #3b465a;
    }}
    @keyframes cardEnter {{
      from {{
        opacity: 0;
        transform: translateY(6px);
      }}
      to {{
        opacity: 1;
        transform: translateY(0);
      }}
    }}
    .card-enter {{
      animation: cardEnter 200ms cubic-bezier(0.2, 0, 0, 1) both;
      animation-delay: var(--stagger-delay, 0ms);
    }}
    @media (prefers-reduced-motion: reduce) {{
      .card-enter,
      * {{
        animation-duration: 0.01ms !important;
        animation-iteration-count: 1 !important;
        transition-duration: 0.01ms !important;
      }}
    }}
  </style>
</head>
<body class="bg-[#0b0f17] text-white min-h-screen flex flex-col antialiased selection:bg-pink-500/20 selection:text-pink-300">

  <!-- Header -->
  <header class="sticky top-0 z-50 border-b border-white/[0.08] bg-[#0b0f17]/85 backdrop-blur-md">
    <div class="max-w-7xl mx-auto px-4 sm:px-6 py-3 flex flex-col md:flex-row md:items-center md:justify-between gap-3">
      
      <!-- Brand & Status -->
      <div class="flex items-center gap-3">
        <span class="inline-flex shrink-0 rounded-full border border-pink-500/20 bg-pink-500/10 p-2 text-pink-400 shadow-[0_0_12px_rgba(236,72,153,0.15)]">
          <svg class="size-5 stroke-current fill-none" viewBox="0 0 24 24" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <circle cx="12" cy="12" r="10"></circle>
            <circle cx="12" cy="12" r="4"></circle>
            <line x1="4.93" y1="4.93" x2="9.17" y2="9.17"></line>
            <line x1="14.83" y1="14.83" x2="19.07" y2="19.07"></line>
            <line x1="14.83" y1="9.17" x2="19.07" y2="4.93"></line>
            <line x1="4.93" y1="19.07" x2="9.17" y2="14.83"></line>
          </svg>
        </span>
        <div>
          <div class="flex items-center gap-2">
            <h1 class="text-base font-semibold text-white tracking-tight">CNCF, ASWF &amp; OSS Issue Tracker</h1>
            <span id="badge-total" class="inline-flex items-center rounded-full border border-pink-500/20 bg-pink-500/10 px-2 py-0.5 text-[10px] font-medium text-pink-400 font-mono tabular-nums">
              0 Active
            </span>
          </div>
          <p class="text-xs text-gray-400 tracking-tight">Active discussions • Unassigned • No open pull requests</p>
        </div>
      </div>

      <!-- Search & External Link -->
      <div class="flex items-center gap-3 w-full md:w-auto">
        <div class="relative flex-1 md:w-72">
          <svg class="size-4 absolute left-3 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none stroke-current fill-none" viewBox="0 0 24 24" stroke-width="1.75">
            <circle cx="11" cy="11" r="8"></circle>
            <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
          </svg>
          <input
            id="search-input"
            type="text"
            placeholder="Search issues, repos, labels, stacks..."
            autocomplete="off"
            class="w-full rounded-lg bg-white/[0.03] hover:bg-white/[0.05] focus:bg-white/[0.07] pl-9 pr-8 py-1.5 text-xs text-white placeholder-gray-500 border border-white/[0.08] focus:border-pink-400/60 focus:ring-2 focus:ring-pink-500/20 focus-visible:outline-none transition-[border-color,box-shadow,background-color] duration-150 ease-out tracking-tight"
          />
          <button id="clear-search" aria-label="Clear search" class="hidden absolute right-2.5 top-1/2 -translate-y-1/2 size-4.5 flex items-center justify-center rounded text-gray-400 hover:text-white hover:bg-white/10 active:scale-[0.96] transition-[color,background-color,transform] duration-150 ease-out text-xs font-mono">✕</button>
        </div>

        <a
          href="https://github.com/aryanpatel99/oss-ssue-tracker"
          target="_blank"
          rel="noreferrer"
          class="shrink-0 inline-flex items-center gap-1.5 text-xs font-mono text-gray-300 hover:text-white transition-[color,background-color,border-color,transform] duration-150 ease-out border border-white/[0.08] hover:border-white/[0.2] rounded-lg ps-2 pe-2.5 py-1.5 bg-white/[0.03] hover:bg-white/[0.06] active:scale-[0.96] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-pink-500/50"
        >
          <svg class="size-3.5 fill-current" viewBox="0 0 24 24"><path d="M12 0C5.37 0 0 5.37 0 12c0 5.31 3.435 9.795 8.205 11.385.6.105.825-.255.825-.57 0-.285-.015-1.23-.015-2.235-3.015.555-3.795-.735-4.035-1.41-.135-.345-.72-1.41-1.23-1.695-.42-.225-1.02-.78-.015-.795.945-.015 1.62.87 1.845 1.23 1.08 1.815 2.805 1.305 3.495.99.105-.78.42-1.305.765-1.605-2.67-.3-5.46-1.335-5.46-5.925 0-1.305.465-2.385 1.23-3.225-.12-.3-.54-1.53.12-3.18 0 0 1.005-.315 3.3 1.23.96-.27 1.98-.405 3-.405s2.04.135 3 .405c2.295-1.56 3.3-1.23 3.3-1.23.66 1.65.24 2.88.12 3.18.765.84 1.23 1.905 1.23 3.225 0 4.605-2.805 5.625-5.475 5.925.435.375.81 1.095.81 2.22 0 1.605-.015 2.895-.015 3.3 0 .315.225.69.825.57A12.02 12.02 0 0024 12c0-6.63-5.37-12-12-12z"/></svg>
          GitHub
        </a>
      </div>
    </div>
  </header>

  <!-- Main Container -->
  <main class="max-w-7xl mx-auto px-4 sm:px-6 py-6 flex-1 w-full flex flex-col gap-5">
    
    <!-- Controls Bar: Concentric Segmented Control + Quick Filter Pills -->
    <div class="flex flex-col md:flex-row md:items-center justify-between gap-3 pb-3 border-b border-white/[0.08]">
      
      <!-- Source Segmented Control: outer rounded-xl (12px), p-1 (4px), inner rounded-lg (8px) = concentric (8 + 4 = 12) -->
      <div class="inline-flex items-center rounded-xl bg-white/[0.03] p-1 border border-white/[0.08] text-xs font-medium self-start shadow-inner">
        <button
          type="button"
          data-source="ALL"
          class="filter-source-btn rounded-lg px-3 py-1 transition-[color,background-color,border-color,box-shadow,transform] duration-150 ease-out active:scale-[0.96] text-white bg-white/[0.08] shadow-sm border border-white/[0.08] focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-pink-400/50"
        >
          All <span id="count-all" class="ml-1 text-[10px] font-mono tabular-nums text-gray-300">0</span>
        </button>
        <button
          type="button"
          data-source="CNCF"
          class="filter-source-btn rounded-lg px-3 py-1 transition-[color,background-color,border-color,box-shadow,transform] duration-150 ease-out active:scale-[0.96] text-gray-400 hover:text-white hover:bg-white/[0.04] focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-sky-400/50"
        >
          CNCF <span id="count-cncf" class="ml-1 text-[10px] font-mono tabular-nums text-gray-500">0</span>
        </button>
        <button
          type="button"
          data-source="ASWF"
          class="filter-source-btn rounded-lg px-3 py-1 transition-[color,background-color,border-color,box-shadow,transform] duration-150 ease-out active:scale-[0.96] text-gray-400 hover:text-white hover:bg-white/[0.04] focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-emerald-400/50"
        >
          ASWF <span id="count-aswf" class="ml-1 text-[10px] font-mono tabular-nums text-gray-500">0</span>
        </button>
        <button
          type="button"
          data-source="LFX"
          class="filter-source-btn rounded-lg px-3 py-1 transition-[color,background-color,border-color,box-shadow,transform] duration-150 ease-out active:scale-[0.96] text-gray-400 hover:text-white hover:bg-white/[0.04] focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-purple-400/50"
        >
          LFX <span id="count-lfx" class="ml-1 text-[10px] font-mono tabular-nums text-gray-500">0</span>
        </button>
        <button
          type="button"
          data-source="NST"
          class="filter-source-btn rounded-lg px-3 py-1 transition-[color,background-color,border-color,box-shadow,transform] duration-150 ease-out active:scale-[0.96] text-gray-400 hover:text-white hover:bg-white/[0.04] focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-teal-400/50"
        >
          NST <span id="count-nst" class="ml-1 text-[10px] font-mono tabular-nums text-gray-500">0</span>
        </button>
        <button
          type="button"
          data-source="GSOC"
          class="filter-source-btn rounded-lg px-3 py-1 transition-[color,background-color,border-color,box-shadow,transform] duration-150 ease-out active:scale-[0.96] text-gray-400 hover:text-white hover:bg-white/[0.04] focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-amber-400/50"
        >
          GSoC <span id="count-gsoc" class="ml-1 text-[10px] font-mono tabular-nums text-gray-500">0</span>
        </button>
        <button
          type="button"
          data-source="STARTUP"
          class="filter-source-btn rounded-lg px-3 py-1 transition-[color,background-color,border-color,box-shadow,transform] duration-150 ease-out active:scale-[0.96] text-gray-400 hover:text-white hover:bg-white/[0.04] focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-pink-400/50"
        >
          Startups <span id="count-startup" class="ml-1 text-[10px] font-mono tabular-nums text-gray-500">0</span>
        </button>
      </div>

      <!-- Quick Filter Pills: tactile active:scale-[0.96] with exact transition properties -->
      <div class="flex items-center gap-1.5 flex-wrap">
        <span class="text-xs text-gray-500 font-mono mr-1 hidden sm:inline">Tags:</span>
        <button
          type="button"
          data-tag="good first"
          class="filter-tag-btn text-[11px] font-mono rounded-full px-2.5 py-0.5 border border-white/[0.08] bg-white/[0.03] text-gray-400 hover:text-gray-200 hover:border-white/[0.15] hover:bg-white/[0.06] transition-[color,background-color,border-color,transform] duration-150 ease-out active:scale-[0.96] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-pink-500/50"
        >
          good first issue
        </button>
        <button
          type="button"
          data-tag="help wanted"
          class="filter-tag-btn text-[11px] font-mono rounded-full px-2.5 py-0.5 border border-white/[0.08] bg-white/[0.03] text-gray-400 hover:text-gray-200 hover:border-white/[0.15] hover:bg-white/[0.06] transition-[color,background-color,border-color,transform] duration-150 ease-out active:scale-[0.96] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-pink-500/50"
        >
          help wanted
        </button>
        <button
          type="button"
          data-tag="bug"
          class="filter-tag-btn text-[11px] font-mono rounded-full px-2.5 py-0.5 border border-white/[0.08] bg-white/[0.03] text-gray-400 hover:text-gray-200 hover:border-white/[0.15] hover:bg-white/[0.06] transition-[color,background-color,border-color,transform] duration-150 ease-out active:scale-[0.96] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-pink-500/50"
        >
          bug
        </button>
        <button
          type="button"
          data-tag="enhancement"
          class="filter-tag-btn text-[11px] font-mono rounded-full px-2.5 py-0.5 border border-white/[0.08] bg-white/[0.03] text-gray-400 hover:text-gray-200 hover:border-white/[0.15] hover:bg-white/[0.06] transition-[color,background-color,border-color,transform] duration-150 ease-out active:scale-[0.96] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-pink-500/50"
        >
          enhancement
        </button>
        <button
          type="button"
          data-tag="Go"
          class="filter-tag-btn text-[11px] font-mono rounded-full px-2.5 py-0.5 border border-white/[0.08] bg-white/[0.03] text-gray-400 hover:text-gray-200 hover:border-white/[0.15] hover:bg-white/[0.06] transition-[color,background-color,border-color,transform] duration-150 ease-out active:scale-[0.96] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-pink-500/50"
        >
          Go
        </button>
        <button
          type="button"
          data-tag="C++"
          class="filter-tag-btn text-[11px] font-mono rounded-full px-2.5 py-0.5 border border-white/[0.08] bg-white/[0.03] text-gray-400 hover:text-gray-200 hover:border-white/[0.15] hover:bg-white/[0.06] transition-[color,background-color,border-color,transform] duration-150 ease-out active:scale-[0.96] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-pink-500/50"
        >
          C++
        </button>
        <button
          type="button"
          data-tag="Python"
          class="filter-tag-btn text-[11px] font-mono rounded-full px-2.5 py-0.5 border border-white/[0.08] bg-white/[0.03] text-gray-400 hover:text-gray-200 hover:border-white/[0.15] hover:bg-white/[0.06] transition-[color,background-color,border-color,transform] duration-150 ease-out active:scale-[0.96] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-pink-500/50"
        >
          Python
        </button>
        <button
          type="button"
          data-tag="TypeScript"
          class="filter-tag-btn text-[11px] font-mono rounded-full px-2.5 py-0.5 border border-white/[0.08] bg-white/[0.03] text-gray-400 hover:text-gray-200 hover:border-white/[0.15] hover:bg-white/[0.06] transition-[color,background-color,border-color,transform] duration-150 ease-out active:scale-[0.96] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-pink-500/50"
        >
          TypeScript
        </button>
      </div>
    </div>

    <!-- Active State & Status Summary -->
    <div class="flex items-center justify-between text-xs text-gray-400">
      <div class="flex items-center gap-2">
        <span>Showing <strong id="visible-count" class="text-white font-mono tabular-nums">0</strong> issues</span>
        <span class="text-gray-600">•</span>
        <span id="active-filter-label" class="text-gray-400 font-medium">All sources</span>
      </div>
      <div class="text-[11px] text-gray-500 font-mono tabular-nums">
        Last updated: <span class="text-gray-400">{last_updated}</span>
      </div>
    </div>

    <!-- Cards Grid -->
    <div id="cards-container" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
      <!-- Generated via JavaScript -->
    </div>

    <!-- Empty State -->
    <div id="empty-state" class="hidden py-16 text-center rounded-2xl border border-dashed border-white/[0.08] bg-white/[0.01] my-4">
      <div class="inline-flex rounded-full border border-pink-500/20 bg-pink-500/10 p-3 mb-3 text-pink-400 shadow-[0_0_16px_rgba(236,72,153,0.15)]">
        <svg class="size-6 stroke-current fill-none" viewBox="0 0 24 24" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <circle cx="12" cy="12" r="10"></circle>
          <line x1="12" y1="8" x2="12" y2="12"></line>
          <line x1="12" y1="16" x2="12.01" y2="16"></line>
        </svg>
      </div>
      <h3 class="text-sm font-semibold text-white tracking-tight mb-1">No matching issues found</h3>
      <p class="text-xs text-gray-400 max-w-sm mx-auto mb-4 tracking-tight">Try clearing your search query or selecting a different source/tag filter.</p>
      <button
        id="reset-filters"
        type="button"
        class="inline-flex items-center text-xs font-mono font-medium text-pink-300 border border-pink-400/30 bg-pink-500/10 px-3.5 py-1.5 rounded-lg hover:bg-pink-500/20 transition-[background-color,border-color,transform] duration-150 ease-out active:scale-[0.96] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-pink-500/50"
      >
        Reset filters
      </button>
    </div>

  </main>

  <!-- Footer -->
  <footer class="border-t border-white/[0.08] bg-[#0b0f17] py-6 mt-12 text-xs text-gray-500">
    <div class="max-w-7xl mx-auto px-4 sm:px-6 flex flex-col sm:flex-row items-center justify-between gap-2">
      <p class="tracking-tight">
        Automatically aggregated from CNCF &amp; ASWF Clotributor &amp; GitHub GraphQL / Search APIs.
      </p>
      <p class="font-mono text-[11px] text-gray-400">
        Updated automatically via GitHub Actions
      </p>
    </div>
  </footer>

  <!-- Raw Issues Data Injection -->
  <script id="issues-data" type="application/json">
{json_data}
  </script>

  <!-- Client-Side Engine -->
  <script>
    (function () {{
      const rawDataElement = document.getElementById('issues-data');
      let issues = [];
      try {{
        issues = JSON.parse(rawDataElement.textContent || '[]');
      }} catch (e) {{
        console.error('Failed to parse issues data:', e);
      }}

      // State
      let currentSource = 'ALL';
      let selectedTag = '';
      let searchQuery = '';

      // Elements
      const container = document.getElementById('cards-container');
      const emptyState = document.getElementById('empty-state');
      const searchInput = document.getElementById('search-input');
      const clearSearchBtn = document.getElementById('clear-search');
      const resetFiltersBtn = document.getElementById('reset-filters');
      const visibleCountEl = document.getElementById('visible-count');
      const badgeTotalEl = document.getElementById('badge-total');
      const countAllEl = document.getElementById('count-all');
      const countCncfEl = document.getElementById('count-cncf');
      const countAsfwEl = document.getElementById('count-aswf');
      const countLfxEl = document.getElementById('count-lfx');
      const countGsocEl = document.getElementById('count-gsoc');
      const countNstEl = document.getElementById('count-nst');
      const countStartupEl = document.getElementById('count-startup');
      const activeFilterLabel = document.getElementById('active-filter-label');
      const sourceButtons = document.querySelectorAll('.filter-source-btn');
      const tagButtons = document.querySelectorAll('.filter-tag-btn');

      // Initialize counters
      const totalCount = issues.length;
      const cncfCount = issues.filter(i => (i.source || '').toUpperCase() === 'CNCF').length;
      const aswfCount = issues.filter(i => (i.source || '').toUpperCase() === 'ASWF').length;
      const lfxCount = issues.filter(i => (i.source || '').toUpperCase() === 'LFX').length;
      const gsocCount = issues.filter(i => (i.source || '').toUpperCase() === 'GSOC').length;
      const nstCount = issues.filter(i => (i.source || '').toUpperCase() === 'NST').length;
      const startupCount = issues.filter(i => (i.source || '').toUpperCase() === 'STARTUP').length;

      badgeTotalEl.textContent = `${{totalCount}} Active`;
      countAllEl.textContent = totalCount;
      countCncfEl.textContent = cncfCount;
      if (countAsfwEl) countAsfwEl.textContent = aswfCount;
      if (countLfxEl) countLfxEl.textContent = lfxCount;
      if (countGsocEl) countGsocEl.textContent = gsocCount;
      if (countNstEl) countNstEl.textContent = nstCount;
      countStartupEl.textContent = startupCount;

      function escapeHtml(str) {{
        if (!str) return '';
        return String(str)
          .replace(/&/g, '&amp;')
          .replace(/</g, '&lt;')
          .replace(/>/g, '&gt;')
          .replace(/"/g, '&quot;')
          .replace(/'/g, '&#039;');
      }}

      function renderCards(filteredIssues) {{
        visibleCountEl.textContent = filteredIssues.length;

        if (filteredIssues.length === 0) {{
          container.innerHTML = '';
          emptyState.classList.remove('hidden');
          return;
        }}

        emptyState.classList.add('hidden');

        const cardsHtml = filteredIssues.map((issue, index) => {{
          const srcUpper = (issue.source || '').toUpperCase();
          const isCncf = srcUpper === 'CNCF';
          const isAswf = srcUpper === 'ASWF';
          const isLfx = srcUpper === 'LFX';
          const isGsoc = srcUpper === 'GSOC';
          const isNst = srcUpper === 'NST';
          let sourceLabel = 'Startup';
          let badgeClasses = 'border-pink-400/20 bg-pink-500/10 text-pink-300';
          let dotClasses = 'bg-pink-400';
          let cardHoverBorder = 'hover:border-pink-500/30';
          let cardHoverGlow = 'hover:shadow-[0_8px_24px_-4px_rgba(0,0,0,0.4),0_0_0_1px_rgba(236,72,153,0.15)]';
          let titleHover = 'group-hover:text-pink-300';

          if (isCncf) {{
            sourceLabel = 'CNCF';
            badgeClasses = 'border-sky-400/20 bg-sky-500/10 text-sky-300';
            dotClasses = 'bg-sky-400';
            cardHoverBorder = 'hover:border-sky-500/30';
            cardHoverGlow = 'hover:shadow-[0_8px_24px_-4px_rgba(0,0,0,0.4),0_0_0_1px_rgba(56,189,248,0.15)]';
            titleHover = 'group-hover:text-sky-300';
          }} else if (isAswf) {{
            sourceLabel = 'ASWF';
            badgeClasses = 'border-emerald-400/20 bg-emerald-500/10 text-emerald-300';
            dotClasses = 'bg-emerald-400';
            cardHoverBorder = 'hover:border-emerald-500/30';
            cardHoverGlow = 'hover:shadow-[0_8px_24px_-4px_rgba(0,0,0,0.4),0_0_0_1px_rgba(52,211,153,0.15)]';
            titleHover = 'group-hover:text-emerald-300';
          }} else if (isLfx) {{
            sourceLabel = 'LFX';
            badgeClasses = 'border-purple-400/20 bg-purple-500/10 text-purple-300';
            dotClasses = 'bg-purple-400';
            cardHoverBorder = 'hover:border-purple-500/30';
            cardHoverGlow = 'hover:shadow-[0_8px_24px_-4px_rgba(0,0,0,0.4),0_0_0_1px_rgba(168,85,247,0.15)]';
            titleHover = 'group-hover:text-purple-300';
          }} else if (isGsoc) {{
            sourceLabel = 'GSoC';
            badgeClasses = 'border-amber-400/20 bg-amber-500/10 text-amber-300';
            dotClasses = 'bg-amber-400';
            cardHoverBorder = 'hover:border-amber-500/30';
            cardHoverGlow = 'hover:shadow-[0_8px_24px_-4px_rgba(0,0,0,0.4),0_0_0_1px_rgba(245,158,11,0.15)]';
            titleHover = 'group-hover:text-amber-300';
          }} else if (isNst) {{
            sourceLabel = 'NST';
            badgeClasses = 'border-teal-400/20 bg-teal-500/10 text-teal-300';
            dotClasses = 'bg-teal-400';
            cardHoverBorder = 'hover:border-teal-500/30';
            cardHoverGlow = 'hover:shadow-[0_8px_24px_-4px_rgba(0,0,0,0.4),0_0_0_1px_rgba(45,212,191,0.15)]';
            titleHover = 'group-hover:text-teal-300';
          }}

          const repo = issue.repo || '';
          const repoUrl = issue.repo_url || `https://github.com/${{repo}}`;
          const title = issue.title || '';
          const number = issue.number || 0;
          const url = issue.url || `https://github.com/${{repo}}/issues/${{number}}`;
          const stack = issue.language || '';
          const opened = issue.opened || '';
          const comments = issue.comments !== undefined ? issue.comments : 0;
          const labels = Array.isArray(issue.labels) ? issue.labels : [];
          const owner = repo ? repo.split('/')[0] : '';
          const avatarUrl = owner ? `https://github.com/${{owner}}.png?size=40` : '';

          // Staggered enter sequence capped at 300ms
          const staggerDelay = Math.min(index * 25, 300);

          // Format labels (max 3, +N if more)
          const displayedLabels = labels.slice(0, 3);
          const extraLabelsCount = labels.length > 3 ? labels.length - 3 : 0;

          const labelsHtml = displayedLabels.map(label => `
            <span class="inline-block rounded-md bg-white/[0.04] border border-white/[0.07] px-1.5 py-0.5 text-[10px] text-gray-300 font-mono tracking-tight truncate max-w-[125px]">
              ${{escapeHtml(label)}}
            </span>
          `).join('') + (extraLabelsCount > 0 ? `
            <span class="inline-block rounded-md bg-white/[0.04] border border-white/[0.07] px-1 py-0.5 text-[10px] text-gray-400 font-mono tabular-nums">
              +${{extraLabelsCount}}
            </span>
          ` : '');

          return `
            <div
              style="--stagger-delay: ${{staggerDelay}}ms;"
              class="group flex flex-col justify-between rounded-xl bg-[#111622]/90 hover:bg-[#141b2b] p-4 border border-white/[0.07] ${{cardHoverBorder}} shadow-[0_2px_8px_rgba(0,0,0,0.25)] ${{cardHoverGlow}} transition-[border-color,box-shadow,background-color,transform] duration-150 ease-out gap-3 card-enter"
            >
              
              <!-- Top Row: Source badge, Repo avatar & name, Opened time -->
              <div class="flex items-center justify-between gap-2">
                <div class="flex items-center gap-2 min-w-0">
                  <span class="inline-flex shrink-0 items-center rounded-full border ${{badgeClasses}} px-2 py-0.5 text-[10px] font-medium tracking-tight font-mono">
                    <span class="size-1.5 rounded-full ${{dotClasses}} mr-1.5 shrink-0"></span>
                    ${{sourceLabel}}
                  </span>
                  <div class="flex items-center gap-1.5 truncate">
                    ${{avatarUrl ? `<img src="${{avatarUrl}}" alt="${{escapeHtml(owner)}}" loading="lazy" class="size-3.5 rounded-full shrink-0 outline outline-1 -outline-offset-1 outline-white/10 bg-white/5" onerror="this.style.display='none'">` : ''}}
                    <a
                      href="${{escapeHtml(repoUrl)}}"
                      target="_blank"
                      rel="noreferrer"
                      class="truncate font-mono text-xs text-gray-300 hover:text-white transition-colors duration-150 tracking-tight"
                      title="${{escapeHtml(repo)}}"
                    >
                      ${{escapeHtml(repo)}}
                    </a>
                  </div>
                </div>
                <time class="shrink-0 text-[11px] text-gray-400 font-mono tabular-nums" title="Opened ${{escapeHtml(opened)}}">${{escapeHtml(opened)}}</time>
              </div>

              <!-- Issue Title & Link -->
              <div class="my-0.5">
                <a
                  href="${{escapeHtml(url)}}"
                  target="_blank"
                  rel="noreferrer"
                  class="font-medium text-sm text-gray-100 ${{titleHover}} transition-colors duration-150 leading-snug tracking-tight line-clamp-2 block"
                  title="${{escapeHtml(title)}}"
                >
                  <span class="text-gray-400 font-normal mr-1 font-mono text-xs tabular-nums">#${{number}}</span>${{escapeHtml(title)}}
                </a>
              </div>

              <!-- Bottom Row: Labels, Language Stack, Comments -->
              <div class="flex items-center justify-between gap-2 pt-2.5 border-t border-white/[0.06] text-xs mt-auto">
                <div class="flex items-center gap-1 overflow-hidden flex-wrap max-h-6">
                  ${{labelsHtml || '<span class="text-[10px] text-gray-600 font-mono">-</span>'}}
                </div>

                <div class="flex items-center gap-2.5 shrink-0 font-mono text-[11px]">
                  ${{stack ? `<span class="text-gray-400">${{escapeHtml(stack)}}</span>` : ''}}
                  <span class="inline-flex items-center gap-1 text-gray-400 tabular-nums" title="${{comments}} comment${{comments === 1 ? '' : 's'}}">
                    <svg class="size-3.5 stroke-current text-gray-400 fill-none" viewBox="0 0 24 24" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
                      <path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z" />
                    </svg>
                    ${{comments > 0 ? comments : '-'}}
                  </span>
                </div>
              </div>

            </div>
          `;
        }}).join('');

        container.innerHTML = cardsHtml;
      }}

      function applyFilters() {{
        let filtered = issues;

        // Source Filter
        if (currentSource !== 'ALL') {{
          filtered = filtered.filter(item => (item.source || '').toUpperCase() === currentSource.toUpperCase());
        }}

        // Tag Filter
        if (selectedTag) {{
          const tagNorm = selectedTag.toLowerCase().replace(/[-\\s]+/g, '');
          filtered = filtered.filter(item => {{
            const labelsMatch = Array.isArray(item.labels) && item.labels.some(l => {{
              const lNorm = l.toLowerCase().replace(/[-\\s]+/g, '');
              return lNorm.includes(tagNorm);
            }});
            const stackMatch = (item.language || '').toLowerCase().includes(selectedTag.toLowerCase());
            return labelsMatch || stackMatch;
          }});
        }}

        // Search Query Filter
        if (searchQuery.trim()) {{
          const q = searchQuery.toLowerCase().trim();
          filtered = filtered.filter(item => {{
            const titleMatch = (item.title || '').toLowerCase().includes(q);
            const repoMatch = (item.repo || '').toLowerCase().includes(q);
            const stackMatch = (item.language || '').toLowerCase().includes(q);
            const numMatch = String(item.number || '').includes(q);
            const labelsMatch = Array.isArray(item.labels) && item.labels.some(l => l.toLowerCase().includes(q));
            return titleMatch || repoMatch || stackMatch || numMatch || labelsMatch;
          }});
        }}

        // Update Label
        let filterParts = [];
        if (currentSource !== 'ALL') {{
          const srcLabels = {{ 'CNCF': 'CNCF', 'ASWF': 'ASWF', 'LFX': 'LFX', 'GSOC': 'GSoC', 'NST': 'NST orgs', 'STARTUP': 'Startups' }};
          filterParts.push(srcLabels[currentSource] || currentSource);
        }}
        if (selectedTag) filterParts.push(`tag: "${{selectedTag}}"`);
        if (searchQuery.trim()) filterParts.push(`search: "${{searchQuery.trim()}}"`);
        activeFilterLabel.textContent = filterParts.length > 0 ? filterParts.join(' • ') : 'All sources';

        renderCards(filtered);
      }}

      // Source Filter Clicks
      sourceButtons.forEach(btn => {{
        btn.addEventListener('click', () => {{
          currentSource = (btn.dataset.source || 'ALL').toUpperCase();
          sourceButtons.forEach(b => {{
            b.classList.remove('text-white', 'bg-white/[0.08]', 'shadow-sm', 'border', 'border-white/[0.08]');
            b.classList.add('text-gray-400');
          }});
          btn.classList.remove('text-gray-400');
          btn.classList.add('text-white', 'bg-white/[0.08]', 'shadow-sm', 'border', 'border-white/[0.08]');
          applyFilters();
        }});
      }});

      // Tag Filter Clicks
      tagButtons.forEach(btn => {{
        btn.addEventListener('click', () => {{
          const tag = btn.dataset.tag;
          if (selectedTag === tag) {{
            selectedTag = '';
            btn.classList.remove('border-pink-400/40', 'text-pink-300', 'bg-pink-500/10', 'shadow-[0_0_12px_rgba(236,72,153,0.15)]');
            btn.classList.add('border-white/[0.08]', 'bg-white/[0.03]', 'text-gray-400');
          }} else {{
            selectedTag = tag;
            tagButtons.forEach(b => {{
              b.classList.remove('border-pink-400/40', 'text-pink-300', 'bg-pink-500/10', 'shadow-[0_0_12px_rgba(236,72,153,0.15)]');
              b.classList.add('border-white/[0.08]', 'bg-white/[0.03]', 'text-gray-400');
            }});
            btn.classList.remove('border-white/[0.08]', 'bg-white/[0.03]', 'text-gray-400');
            btn.classList.add('border-pink-400/40', 'text-pink-300', 'bg-pink-500/10', 'shadow-[0_0_12px_rgba(236,72,153,0.15)]');
          }}
          applyFilters();
        }});
      }});

      // Search Handling
      searchInput.addEventListener('input', (e) => {{
        searchQuery = e.target.value;
        if (searchQuery.length > 0) {{
          clearSearchBtn.classList.remove('hidden');
        }} else {{
          clearSearchBtn.classList.add('hidden');
        }}
        applyFilters();
      }});

      clearSearchBtn.addEventListener('click', () => {{
        searchInput.value = '';
        searchQuery = '';
        clearSearchBtn.classList.add('hidden');
        searchInput.focus();
        applyFilters();
      }});

      resetFiltersBtn.addEventListener('click', () => {{
        currentSource = 'ALL';
        selectedTag = '';
        searchQuery = '';
        searchInput.value = '';
        clearSearchBtn.classList.add('hidden');

        sourceButtons.forEach(b => {{
          if ((b.dataset.source || '').toUpperCase() === 'ALL') {{
            b.classList.add('text-white', 'bg-white/[0.08]', 'shadow-sm', 'border', 'border-white/[0.08]');
            b.classList.remove('text-gray-400');
          }} else {{
            b.classList.remove('text-white', 'bg-white/[0.08]', 'shadow-sm', 'border', 'border-white/[0.08]');
            b.classList.add('text-gray-400');
          }}
        }});

        tagButtons.forEach(b => {{
          b.classList.remove('border-pink-400/40', 'text-pink-300', 'bg-pink-500/10', 'shadow-[0_0_12px_rgba(236,72,153,0.15)]');
          b.classList.add('border-white/[0.08]', 'bg-white/[0.03]', 'text-gray-400');
        }});

        applyFilters();
      }});

      // Initial Render
      applyFilters();
    }})();
  </script>
</body>
</html>
"""
