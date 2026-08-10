"""Tests for attribution report safety and content."""

from pathlib import Path

from topic_3_agent.inspection import Citation, InspectionResult, Source
from topic_3_agent.report import render_report, write_report


def test_report_escapes_model_data_but_preserves_google_snippet() -> None:
    result = InspectionResult(
        grounding_types={"google_search", "google_maps"},
        sources=[Source("maps", "Cafe <One>", "https://maps.test/?a=1&b=2", "p<1")],
        citations=[Citation("claim <x>", 0, 5, (0,))],
        search_suggestion_html='<div class="google">Provided snippet</div>',
        maps_widget_context_token="token<unsafe>",
    )
    html = render_report("answer <script>alert(1)</script>", result)
    assert "&lt;script&gt;" in html
    assert "Cafe &lt;One&gt;" in html
    assert '<div class="google">Provided snippet</div>' in html
    assert "token&lt;unsafe&gt;" in html
    path = write_report("answer", result, Path("artifacts/test_report.html"))
    assert path.exists()
    assert "Google Maps" in path.read_text(encoding="utf-8")


def test_router_writes_the_single_grounding_report() -> None:
    result = InspectionResult()
    path = write_report(
        "router answer", result, Path("artifacts/grounding_report.html")
    )
    assert path.name == "grounding_report.html"
    assert "router answer" in path.read_text(encoding="utf-8")
