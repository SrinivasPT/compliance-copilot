# test_intent_classification.py

import pytest
import os
from agents.rau_agent import RAUAgent, RetrievalIntent
from llm_client import LLMClient


@pytest.fixture(scope="module")
def llm_client():
    """Create a real LLM client that calls DeepSeek API."""
    # Ensure the API key is set
    if not os.environ.get("DEEPSEEK_API_KEY"):
        pytest.skip("DEEPSEEK_API_KEY not set in environment")
    return LLMClient()


# Test cases for the classifier
TEST_CASES = [
    # (query, expected_intent, expected_rau_id, expected_risk_id)
    ("What risks does RAU-001 have?", RetrievalIntent.RISKS, "RAU-001", None),
    ("Tell me about RAU-005", RetrievalIntent.OVERVIEW, "RAU-005", None),
    (
        "How does CTRL-201 mitigate RISK-101 in RAU-003?",
        RetrievalIntent.CONTROLS_FOR_SPECIFIC_RISK,
        "RAU-003",
        "RISK-101",
    ),
    (
        "Walk me through the process for wire transfers",
        RetrievalIntent.PROCESS_FLOW,
        None,
        None,
    ),
    (
        "What feeds into RAU-007?",
        RetrievalIntent.UPSTREAM_DEPENDENCIES,
        "RAU-007",
        None,
    ),
    (
        "Are there any control gaps in RAU-002?",
        RetrievalIntent.CONTROL_GAP,
        "RAU-002",
        None,
    ),
    (
        "What SOX requirements apply to RAU-010?",
        RetrievalIntent.REGULATORY,
        "RAU-010",
        None,
    ),
]


@pytest.mark.parametrize("query,expected_intent,expected_rau,expected_risk", TEST_CASES)
def test_intent_classification(
    llm_client, query, expected_intent, expected_rau, expected_risk
):
    """Test that the LLM classifier correctly identifies intents using real API calls."""
    agent = RAUAgent(llm_client)
    classified = agent._classify_with_llm(query)

    assert classified is not None, f"Classification failed for query: {query}"
    assert classified.primary_intent == expected_intent, (
        f"Expected intent {expected_intent} but got {classified.primary_intent} "
        f"for query: {query}"
    )

    if expected_rau:
        assert classified.rau_id == expected_rau, (
            f"Expected RAU ID {expected_rau} but got {classified.rau_id} "
            f"for query: {query}"
        )

    if expected_risk:
        assert classified.risk_id == expected_risk, (
            f"Expected risk ID {expected_risk} but got {classified.risk_id} "
            f"for query: {query}"
        )


def test_agent_full_flow(llm_client):
    """Integration test for the full agent flow with real API calls."""
    agent = RAUAgent(llm_client)
    query = "What risks does RAU-001 have?"

    # Test plan phase
    context = agent.plan(query)
    assert context is not None
    assert context.metadata is not None

    classified = context.metadata.get("classified_query")
    assert classified is not None
    assert classified.primary_intent == RetrievalIntent.RISKS
    assert classified.rau_id == "RAU-001"


def test_classification_with_no_rau(llm_client):
    """Test classification when no specific RAU is mentioned."""
    agent = RAUAgent(llm_client)
    query = "What are the best practices for wire transfer compliance?"

    classified = agent._classify_with_llm(query)
    assert classified is not None
    # Should handle queries without specific RAU IDs
    assert classified.rau_id is None or classified.rau_id == "null"
