# agents/base_agent.py - update the BaseAgent to support model selection

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
import re


@dataclass
class AgentContext:
    """Holds the facts and metadata accumulated by an agent during processing."""

    # Retrieved facts from the knowledge graph
    rau_details: Optional[Dict[str, Any]] = None
    risks: Optional[List] = None
    controls: Optional[List] = None
    process_steps: Optional[List] = None
    input_raus: Optional[List] = None
    handoff_raus: Optional[List] = None
    mcr_mappings: Optional[List] = None
    third_parties: Optional[List] = None

    # New fields for semantic/hybrid retrieval
    semantic_context: Optional[List[Dict]] = (
        None  # For narrative/semantic search results
    )
    similar_entities: Optional[Dict] = None  # For similar RAUs/controls/risks found

    # Metadata about the query and retrieval
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_text(self) -> str:
        """Convert the context to a readable text format for LLM prompts."""
        sections = []

        if self.rau_details:
            sections.append(f"RAU Details:\n{self.rau_details}")

        if self.risks:
            sections.append(f"Risks ({len(self.risks)}):\n{self.risks}")

        if self.controls:
            sections.append(f"Controls ({len(self.controls)}):\n{self.controls}")

        if self.process_steps:
            sections.append(
                f"Process Steps ({len(self.process_steps)}):\n{self.process_steps}"
            )

        if self.input_raus:
            sections.append(
                f"Upstream Dependencies ({len(self.input_raus)}):\n{self.input_raus}"
            )

        if self.handoff_raus:
            sections.append(
                f"Downstream Dependencies ({len(self.handoff_raus)}):\n{self.handoff_raus}"
            )

        if self.mcr_mappings:
            sections.append(
                f"MCR Mappings ({len(self.mcr_mappings)}):\n{self.mcr_mappings}"
            )

        if self.third_parties:
            sections.append(
                f"Third Parties ({len(self.third_parties)}):\n{self.third_parties}"
            )

        # Format semantic context
        if self.semantic_context:
            sections.append(
                f"\nSemantic Search Results ({len(self.semantic_context)}):"
            )
            for i, result in enumerate(self.semantic_context[:5], 1):  # Limit to top 5
                sections.append(f"\n[Result {i}] (score: {result.get('score', 0):.2f})")
                sections.append(result.get("text", ""))

        # Format similar entities
        if self.similar_entities:
            if self.similar_entities.get("raus"):
                sections.append(
                    "\nSimilar RAUs ({}):".format(len(self.similar_entities["raus"]))
                )
                for rau in self.similar_entities["raus"][:3]:  # Top 3
                    sections.append(
                        f"- {rau.get('id')} (similarity: {rau.get('score', 0):.2f})"
                    )

            if self.similar_entities.get("controls"):
                sections.append(
                    "\nSimilar Controls ({}):".format(
                        len(self.similar_entities["controls"])
                    )
                )
                for control in self.similar_entities["controls"][:3]:  # Top 3
                    sections.append(
                        f"- {control.get('id')} (similarity: {control.get('score', 0):.2f})"
                    )

            if self.similar_entities.get("risks"):
                sections.append(
                    "\nSimilar Risks ({}):".format(len(self.similar_entities["risks"]))
                )
                for risk in self.similar_entities["risks"][:3]:  # Top 3
                    sections.append(
                        f"- {risk.get('id')} (similarity: {risk.get('score', 0):.2f})"
                    )

        if not sections:
            return "No evidence retrieved."

        return "\n\n".join(sections)

    def is_empty(self) -> bool:
        """Check if the context has any retrieved data."""
        return not any(
            [
                self.rau_details,
                self.risks,
                self.controls,
                self.process_steps,
                self.input_raus,
                self.handoff_raus,
                self.mcr_mappings,
                self.third_parties,
                self.semantic_context,
                self.similar_entities,
            ]
        )


class ConversationMemory:
    """Maintains conversation history for context enrichment."""

    def __init__(self, max_turns: int = 10):
        """
        Initialize conversation memory.

        Args:
            max_turns: Maximum number of conversation turns to remember
        """
        self.max_turns = max_turns
        self.exchanges = []  # List of (user_query, assistant_response) tuples

    def add_exchange(self, user_query: str, assistant_response: str):
        """
        Add a conversation exchange to memory.

        Args:
            user_query: User's question
            assistant_response: Assistant's answer
        """
        self.exchanges.append((user_query, assistant_response))

        # Keep only the last max_turns exchanges
        if len(self.exchanges) > self.max_turns:
            self.exchanges = self.exchanges[-self.max_turns :]

    def get_last_rau_id(self) -> Optional[str]:
        """
        Extract the last mentioned RAU ID from conversation history.

        Returns:
            Last RAU ID mentioned or None
        """
        # Search in reverse order (most recent first)
        for user_query, assistant_response in reversed(self.exchanges):
            # Look for RAU-XXX pattern
            match = re.search(
                r"RAU-\d+", user_query + " " + assistant_response, re.IGNORECASE
            )
            if match:
                return match.group(0).upper()

        return None

    def enrich_query(self, query: str) -> str:
        """
        Enrich the current query with context from conversation history.

        Args:
            query: Current user query

        Returns:
            Enriched query with historical context
        """
        # If query mentions "it", "that", "this RAU", etc., try to add context
        needs_context = any(
            word in query.lower() for word in ["it", "that", "this", "the rau"]
        )

        if needs_context and self.exchanges:
            # Add the last RAU ID if available
            last_rau = self.get_last_rau_id()
            if last_rau:
                # Check if query already mentions a RAU ID
                if not re.search(r"RAU-\d+", query, re.IGNORECASE):
                    return f"{query} (referring to {last_rau})"

        return query

    def get_recent_context(self, num_turns: int = 3) -> str:
        """
        Get a formatted string of recent conversation turns.

        Args:
            num_turns: Number of recent turns to include

        Returns:
            Formatted conversation history
        """
        if not self.exchanges:
            return ""

        recent = self.exchanges[-num_turns:]
        lines = []

        for i, (user_query, assistant_response) in enumerate(recent, 1):
            lines.append(f"Turn {i}:")
            lines.append(f"User: {user_query}")
            lines.append(
                f"Assistant: {assistant_response[:200]}..."
            )  # Truncate long responses
            lines.append("")

        return "\n".join(lines)


class BaseAgent:
    def __init__(
        self,
        name: str,
        system_prompt: str,
        llm_client,
        classification_model: str = "gpt-3.5-turbo",
    ):
        self.name = name
        self.system_prompt = system_prompt
        self.llm = llm_client
        self.classification_model = (
            classification_model  # Fast model for classification
        )
        self.conversation_memory = ConversationMemory()  # Add conversation memory

    def handle_query(self, query: str) -> str:
        """
        Main entry point for processing a query.
        Orchestrates the plan-retrieve-execute flow.
        """
        # Enrich query with conversation context
        enriched_query = self.conversation_memory.enrich_query(query)

        # Plan: Determine what to retrieve
        context = self.plan(enriched_query)

        # Retrieve: Fetch relevant facts
        context = self.retrieve(enriched_query, context)

        # Execute: Generate response using LLM
        response = self.execute(enriched_query, context)

        # Store in conversation memory
        self.conversation_memory.add_exchange(query, response)

        return response

    def plan(self, query: str) -> AgentContext:
        """Override in subclass to implement planning logic."""
        return AgentContext()

    def retrieve(self, query: str, context: AgentContext) -> AgentContext:
        """Override in subclass to implement retrieval logic."""
        return context

    def execute(self, query: str, context: AgentContext) -> str:
        """Override in subclass to implement execution logic."""
        return "Not implemented"
