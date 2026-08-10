"""Render an inspectable HTML report for grounded ADK responses."""

from __future__ import annotations

from html import escape
from pathlib import Path

from .inspection import InspectionResult


def render_report(answer: str, inspection: InspectionResult) -> str:
    """Build a safe HTML grounding report.

    Args:
        answer: Final natural-language agent response.
        inspection: Normalized grounding details for the invocation.

    Returns:
        Complete HTML document. Agent text and source data are escaped. The
        Google-provided Search suggestion snippet is intentionally preserved as
        HTML because its service contract requires rendering it as returned.
    """
    source_items = "".join(
        "<li><strong>{kind}</strong>: <a href=\"{url}\">{title}</a>{place}</li>".format(
            kind=escape(source.kind),
            url=escape(source.url, quote=True),
            title=escape(source.title),
            place=(f" — Place ID: {escape(source.place_id)}" if source.place_id else ""),
        )
        for source in inspection.sources
    ) or "<li>No native grounding sources were returned.</li>"
    citations = "".join(
        f"<li>{escape(citation.text)} → source indexes "
        f"{escape(str(list(citation.source_indexes)))}</li>"
        for citation in inspection.citations
    ) or "<li>No citation relationships were returned.</li>"
    suggestion = inspection.search_suggestion_html or "<p>Not returned.</p>"
    token = escape(inspection.maps_widget_context_token) or "Not returned."
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>ADK Grounding Report</title>
<style>body{{font:16px system-ui;max-width:960px;margin:2rem auto;padding:0 1rem;line-height:1.5}}pre{{white-space:pre-wrap;background:#f5f5f5;padding:1rem}}code{{overflow-wrap:anywhere}}</style>
</head><body>
<h1>ADK Grounding Report</h1>
<h2>Final response</h2><pre>{escape(answer)}</pre>
<h2>Sources</h2><ol>{source_items}</ol>
<h2>Citation relationships</h2><ol>{citations}</ol>
<h2>Google Search suggestions</h2><div>{suggestion}</div>
<h2>Google Maps widget context token</h2><code>{token}</code>
<p>Place information above is attributed to <span translate="no">Google Maps</span>.</p>
</body></html>"""


def write_report(
    answer: str,
    inspection: InspectionResult,
    path: Path = Path("artifacts/grounding_report.html"),
) -> Path:
    """Write the current grounding report and return its resolved path."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_report(answer, inspection), encoding="utf-8")
    return path.resolve()
