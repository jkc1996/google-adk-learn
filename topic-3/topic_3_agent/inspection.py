"""Extract readable grounding, citation, and MCP details from ADK events."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from typing import Any, Iterable, Sequence

from google.adk.events import Event


@dataclass(frozen=True)
class Source:
    """One web or Maps source returned by native grounding."""

    kind: str
    title: str
    url: str
    place_id: str | None = None


@dataclass(frozen=True)
class Citation:
    """Relationship between a response segment and its source indexes."""

    text: str
    start_index: int | None
    end_index: int | None
    source_indexes: tuple[int, ...]


@dataclass
class InspectionResult:
    """Normalized educational view accumulated from one or more ADK events."""

    grounding_types: set[str] = field(default_factory=set)
    queries: list[str] = field(default_factory=list)
    sources: list[Source] = field(default_factory=list)
    citations: list[Citation] = field(default_factory=list)
    search_suggestion_html: str = ""
    maps_widget_context_token: str = ""
    retrieved_urls: list[tuple[str, str]] = field(default_factory=list)
    function_calls: list[dict[str, Any]] = field(default_factory=list)
    function_responses: list[dict[str, Any]] = field(default_factory=list)

    @property
    def is_grounded(self) -> bool:
        """Return whether native grounding or an explicit MCP tool was observed."""
        return bool(
            self.grounding_types
            or self.sources
            or self.function_calls
            or self.retrieved_urls
        )


def event_text(event: Event) -> str:
    """Return all textual parts from an ADK event joined together."""
    if not event.content:
        return ""
    return "".join(part.text or "" for part in event.content.parts or [])


def event_category(event: Event) -> str:
    """Classify an event as error, tool activity, text, final, or other."""
    if event.error_code or event.error_message:
        return "error"
    if event.get_function_calls():
        return "function_call"
    if event.get_function_responses():
        return "function_response"
    if event.is_final_response():
        return "final_response"
    if event_text(event):
        return "text"
    if event.grounding_metadata:
        return "grounding_metadata"
    return "other"


def _value(item: Any, name: str, default: Any = None) -> Any:
    """Read one field from either a Pydantic object or plain dictionary."""
    if isinstance(item, dict):
        return item.get(name, default)
    return getattr(item, name, default)


def _extract_url_metadata(event: Event) -> list[tuple[str, str]]:
    """Extract URL Context status from compatible ADK/custom metadata forms.

    ADK 2.6.2's ``Event`` does not expose ``url_context_metadata`` directly.
    This compatibility reader also accepts it inside ``custom_metadata`` so the
    formatter remains useful if a callback or future ADK release preserves it.
    """
    metadata = getattr(event, "url_context_metadata", None)
    if metadata is None and event.custom_metadata:
        metadata = event.custom_metadata.get("url_context_metadata")
    entries = _value(metadata, "url_metadata", []) if metadata else []
    return [
        (
            str(_value(entry, "retrieved_url", "")),
            str(_value(entry, "url_retrieval_status", "unknown")),
        )
        for entry in entries or []
    ]


def inspect_events(events: Iterable[Event]) -> InspectionResult:
    """Normalize grounding metadata and function activity from ADK events.

    Args:
        events: Live runner events or stored session events in chronological
            order.

    Returns:
        One aggregate result containing queries, sources, citations, URL
        statuses, and MCP calls/responses. The input events are not modified.
    """
    result = InspectionResult()
    for event in events:
        for call in event.get_function_calls():
            result.function_calls.append({"tool": call.name, "arguments": call.args})
        for response in event.get_function_responses():
            result.function_responses.append(
                {"tool": response.name, "result": response.response}
            )
        result.retrieved_urls.extend(_extract_url_metadata(event))

        metadata = event.grounding_metadata
        if not metadata:
            continue
        result.queries.extend(metadata.web_search_queries or [])
        if metadata.web_search_queries:
            result.grounding_types.add("google_search")
        if metadata.search_entry_point and metadata.search_entry_point.rendered_content:
            result.search_suggestion_html = metadata.search_entry_point.rendered_content
        if metadata.google_maps_widget_context_token:
            result.maps_widget_context_token = metadata.google_maps_widget_context_token
            result.grounding_types.add("google_maps")

        for chunk in metadata.grounding_chunks or []:
            if chunk.web:
                result.grounding_types.add("google_search")
                result.sources.append(
                    Source("web", chunk.web.title or "Web source", chunk.web.uri or "")
                )
            elif chunk.maps:
                result.grounding_types.add("google_maps")
                result.sources.append(
                    Source(
                        "maps",
                        chunk.maps.title or "Google Maps source",
                        chunk.maps.uri or "",
                        chunk.maps.place_id,
                    )
                )
            elif chunk.retrieved_context:
                result.grounding_types.add("url_context")
                result.sources.append(
                    Source(
                        "url_context",
                        chunk.retrieved_context.title or "Retrieved URL",
                        chunk.retrieved_context.uri or "",
                    )
                )
        for support in metadata.grounding_supports or []:
            segment = support.segment
            result.citations.append(
                Citation(
                    text=(segment.text if segment else "") or "",
                    start_index=segment.start_index if segment else None,
                    end_index=segment.end_index if segment else None,
                    source_indexes=tuple(support.grounding_chunk_indices or []),
                )
            )
    if result.retrieved_urls:
        result.grounding_types.add("url_context")
    return result


def print_inspection(result: InspectionResult) -> None:
    """Print one normalized grounding/tool summary to standard output."""
    print("\n--- Grounding and tool inspection ---")
    print("Grounded:", "yes" if result.is_grounded else "no")
    print("Types:", ", ".join(sorted(result.grounding_types)) or "none")
    for query in result.queries:
        print(f"Query: {query}")
    for index, source in enumerate(result.sources, start=1):
        suffix = f" | Place ID: {source.place_id}" if source.place_id else ""
        print(f"Source {index} [{source.kind}]: {source.title} | {source.url}{suffix}")
    for citation in result.citations:
        print(
            f"Citation: {citation.text!r} -> source indexes "
            f"{list(citation.source_indexes)}"
        )
    for url, status in result.retrieved_urls:
        print(f"URL Context: {url} | status={status}")
    for call in result.function_calls:
        print(f"MCP call: {call['tool']} arguments={json.dumps(call['arguments'], default=str)}")
    for response in result.function_responses:
        print(f"MCP response: {response['tool']} result={json.dumps(response['result'], default=str)}")
    if result.maps_widget_context_token:
        print("Maps widget context token: returned (written to the HTML report)")
    if result.search_suggestion_html:
        print("Google Search suggestions: returned (written to the HTML report)")
    print("--- End inspection ---\n")


def print_event_timeline(events: Sequence[Event]) -> None:
    """Print concise chronological ADK event details for the ``/events`` command."""
    print("\n--- ADK event timeline ---")
    for number, event in enumerate(events, start=1):
        print(
            f"[{number}] category={event_category(event)} author={event.author!r} "
            f"final={event.is_final_response()} id={event.id} "
            f"invocation={event.invocation_id}"
        )
        text = event_text(event).strip()
        if text:
            print(f"    text={text}")
        for call in event.get_function_calls():
            print(f"    tool={call.name} arguments={json.dumps(call.args, default=str)}")
        for response in event.get_function_responses():
            print(
                f"    tool={response.name} "
                f"result={json.dumps(response.response, default=str)}"
            )
        if event.grounding_metadata:
            print("    native_grounding_metadata=present")
        if event.error_code or event.error_message:
            print(f"    error={event.error_code}: {event.error_message}")
    if not events:
        print("(No events yet.)")
    print("--- End events ---\n")
