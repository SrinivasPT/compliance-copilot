# agents/assessment_agent.py

from .base_agent import BaseAgent, AgentContext
from skills.generation import get_evidence_pack
import re


class AssessmentAgent(BaseAgent):
    """Helps fill out operational risk questionnaires with evidence."""

    def __init__(self, llm_client):
        system_prompt = """You are an assessment specialist at a large US bank.
You help RAU owners complete risk and compliance assessments.

Your approach:
- For each question, gather all relevant evidence
- Draft a response that cites specific controls, risks, and process steps
- Never guess - if evidence is unclear, flag it for the owner to review
- Keep responses concise and directly address the question"""

        super().__init__("Assessment Agent", system_prompt, llm_client)

    def plan(self, query: str) -> AgentContext:
        """Determine what we need for this assessment question."""
        context = AgentContext()

        # Extract RAU ID
        rau_match = re.search(r"RAU[-\s]*(\d+)", query, re.IGNORECASE)
        if rau_match:
            context.rau_details = {"id": f"RAU-{rau_match.group(1)}"}

        return context

    def retrieve(self, query: str, context: AgentContext) -> AgentContext:
        """Get the evidence pack - everything about this RAU."""
        if not context.rau_details or "id" not in context.rau_details:
            return context

        rau_id = context.rau_details["id"]

        # The Evidence Pack is a comprehensive collection
        # This skill fetches everything in one go
        context = get_evidence_pack(rau_id, context)

        return context

    def execute(self, query: str, context: AgentContext) -> str:
        """Draft assessment response with evidence."""

        # Use the specialized generation skill
        prompt = f"""You are an assessment specialist.

## Assessment Question
{query}

## Evidence Pack
{context.to_text()}

## Instructions
Draft an assessment response that:
1. Directly answers the question
2. Cites specific evidence (control IDs, process steps)
3. Notes any gaps in evidence
4. Suggests a residual risk rating if applicable

## Draft Response:"""

        response = self.llm.complete(prompt)
        return response
