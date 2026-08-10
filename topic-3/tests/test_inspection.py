"""Synthetic metadata and event inspection tests; no network is used."""

from google.adk.events import Event
from google.genai import types

from topic_3_agent.inspection import event_category, inspect_events


def grounded_event() -> Event:
    return Event(
        id="ground-1",
        invocation_id="inv-1",
        author="grounded_travel_research_agent",
        content=types.Content(role="model", parts=[types.Part(text="Grounded answer")]),
        grounding_metadata=types.GroundingMetadata(
            web_search_queries=["current ADK release"],
            search_entry_point=types.SearchEntryPoint(
                rendered_content="<div>Google suggestions</div>"
            ),
            google_maps_widget_context_token="maps-widget-token",
            grounding_chunks=[
                types.GroundingChunk(
                    web=types.GroundingChunkWeb(
                        title="ADK docs", uri="https://example.test/adk"
                    )
                ),
                types.GroundingChunk(
                    maps=types.GroundingChunkMaps(
                        title="Example Cafe",
                        uri="https://maps.google.com/example",
                        place_id="places/example",
                    )
                ),
                types.GroundingChunk(
                    retrieved_context=types.GroundingChunkRetrievedContext(
                        title="Provided page", uri="https://example.test/page"
                    )
                ),
            ],
            grounding_supports=[
                types.GroundingSupport(
                    segment=types.Segment(start_index=0, end_index=8, text="Grounded"),
                    grounding_chunk_indices=[0, 1],
                )
            ],
        ),
        custom_metadata={
            "url_context_metadata": {
                "url_metadata": [
                    {
                        "retrieved_url": "https://example.test/page",
                        "url_retrieval_status": "URL_RETRIEVAL_STATUS_SUCCESS",
                    }
                ]
            }
        },
    )


def test_native_grounding_and_url_context_are_extracted() -> None:
    result = inspect_events([grounded_event()])
    assert result.is_grounded
    assert result.grounding_types == {"google_search", "google_maps", "url_context"}
    assert result.queries == ["current ADK release"]
    assert [source.kind for source in result.sources] == ["web", "maps", "url_context"]
    assert result.sources[1].place_id == "places/example"
    assert result.citations[0].source_indexes == (0, 1)
    assert result.search_suggestion_html.startswith("<div>")
    assert result.maps_widget_context_token == "maps-widget-token"
    assert result.retrieved_urls[0][0] == "https://example.test/page"


def test_mcp_call_response_and_final_event_are_classified() -> None:
    call = Event(
        id="call-event",
        invocation_id="inv-2",
        author="grounded_travel_research_agent",
        content=types.Content(
            role="model",
            parts=[types.Part(function_call=types.FunctionCall(
                id="call-1", name="search_places", args={"text_query": "cafes in Pune"}
            ))],
        ),
    )
    response = Event(
        id="response-event",
        invocation_id="inv-2",
        author="grounded_travel_research_agent",
        content=types.Content(
            role="user",
            parts=[types.Part(function_response=types.FunctionResponse(
                id="call-1", name="search_places", response={"places": []}
            ))],
        ),
    )
    final = Event(
        id="final-event",
        invocation_id="inv-2",
        author="grounded_travel_research_agent",
        content=types.Content(role="model", parts=[types.Part(text="No places found")]),
    )
    result = inspect_events([call, response, final])
    assert event_category(call) == "function_call"
    assert event_category(response) == "function_response"
    assert event_category(final) == "final_response"
    assert result.function_calls[0]["tool"] == "search_places"
    assert result.function_responses[0]["result"] == {"places": []}


def test_plain_response_is_not_grounded() -> None:
    event = Event(
        id="plain", invocation_id="inv", author="agent",
        content=types.Content(role="model", parts=[types.Part(text="Hello")]),
    )
    assert not inspect_events([event]).is_grounded
