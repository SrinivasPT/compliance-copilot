# main.py with routing

from agents.rau_agent import RAUAgent
from agents.assessment_agent import AssessmentAgent
from llm_client import LLMClient
from config import DatabaseConfig
from skills.retrieval import init_connection_pool
import os


def route_query(query: str) -> str:
    """Simple keyword-based routing. No LLM needed yet."""

    query_lower = query.lower()

    # Assessment-related keywords
    assessment_keywords = [
        "assess",
        "questionnaire",
        "inherent risk",
        "residual risk",
        "risk rating",
        "compliance assessment",
        "fill out",
    ]

    if any(kw in query_lower for kw in assessment_keywords):
        return "assessment"

    # Everything else goes to RAU Agent for now
    return "rau"


def main():
    # Check if API key is available
    if not os.environ.get("DEEPSEEK_API_KEY"):
        print("Error: DEEPSEEK_API_KEY environment variable not set")
        print("Please set your DeepSeek API key before running")
        return

    # Initialize database connection pool
    print("Initializing database connection...")
    try:
        db_config = DatabaseConfig()
        init_connection_pool(db_config)
        print("Database connection initialized successfully")
    except Exception as e:
        print(f"Error initializing database: {e}")
        return

    # Use real LLM client
    llm = LLMClient()

    agents = {"rau": RAUAgent(llm), "assessment": AssessmentAgent(llm)}

    test_queries = [
        "What controls does RAU-001 have?",  # Should route to RAU
        "Help me assess the residual risk for RAU-001",  # Should route to Assessment
        "What is the process flow for wire transfers in RAU-001?",  # Should route to RAU
    ]

    for query in test_queries:
        agent_type = route_query(query)
        print(f"\n{'=' * 60}")
        print(f"USER: {query}")
        print(f"ROUTED TO: {agent_type}")
        print("=" * 60)

        agent = agents[agent_type]
        try:
            response = agent.handle_query(query)
            print(f"\nRESPONSE: {response}")
        except Exception as e:
            print(f"\nERROR: {e}")
            print("Note: Make sure your DeepSeek API key is valid and has credits")


if __name__ == "__main__":
    main()
