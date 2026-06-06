# skills/query_rewriter.py
"""Query rewriting for improved retrieval."""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


class QueryRewriter:
    """
    Rewrites user queries for better retrieval.
    Expands abbreviations, adds synonyms, extracts key concepts.
    """

    def __init__(self, llm_client):
        """
        Initialize the query rewriter.

        Args:
            llm_client: LLM client for query rewriting
        """
        self.llm = llm_client

    def rewrite(self, query: str, rau_id: Optional[str] = None) -> str:
        """
        Rewrite query for better retrieval.

        Args:
            query: Original user query
            rau_id: Optional RAU identifier for context

        Returns:
            Rewritten query optimized for retrieval
        """
        try:
            prompt = self._build_rewrite_prompt(query, rau_id)
            rewritten = self.llm.complete(prompt, temperature=0.0, max_tokens=200)

            # Clean up the response
            rewritten = rewritten.strip()

            logger.info(f"Query rewritten: '{query}' -> '{rewritten}'")
            return rewritten

        except Exception as e:
            logger.error(f"Query rewriting failed: {e}, using original query")
            return query

    def _build_rewrite_prompt(self, query: str, rau_id: Optional[str]) -> str:
        """Build the LLM prompt for query rewriting."""

        context_clause = f" in the context of {rau_id}" if rau_id else ""

        prompt = f"""Rewrite this query for better document retrieval{context_clause}.

Rules:
1. Expand abbreviations (e.g., "ctrl" -> "control", "MCR" -> "minimum control requirement")
2. Add relevant synonyms (e.g., "risk" + "threat" + "vulnerability")
3. Extract and emphasize key concepts
4. Keep banking and compliance terminology
5. Return ONLY the rewritten query, no explanation
6. If the query is already clear, return it as-is

Original query: {query}

Rewritten query:"""

        return prompt


# Singleton instance
_query_rewriter = None


def get_query_rewriter(llm_client) -> QueryRewriter:
    """Get or create the query rewriter instance."""
    global _query_rewriter
    if _query_rewriter is None:
        _query_rewriter = QueryRewriter(llm_client)
    return _query_rewriter
