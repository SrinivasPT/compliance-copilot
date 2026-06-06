# skills/retrieval_pipeline.py
"""Multi-stage retrieval pipeline."""

import logging
from typing import List, Dict, Optional
from config import RetrievalConfig
from skills.query_rewriter import get_query_rewriter
from skills.hybrid_retrieval import get_hybrid_service

logger = logging.getLogger(__name__)


class RetrievalPipeline:
    """
    Multi-stage retrieval pipeline.

    Stage 1: Broad retrieval via hybrid search (50 candidates)
    Stage 2: Reranking (SKIPPED - will add later)
    Stage 3: Return top 5-10 most relevant
    """

    def __init__(self, llm_client, config: Optional[RetrievalConfig] = None):
        """
        Initialize the retrieval pipeline.

        Args:
            llm_client: LLM client for query rewriting
            config: Retrieval configuration
        """
        self.config = config or RetrievalConfig()
        self.query_rewriter = get_query_rewriter(llm_client)
        self.hybrid_service = get_hybrid_service(config)

        logger.info("RetrievalPipeline initialized")

    def retrieve(
        self,
        query: str,
        rau_id: Optional[str] = None,
        top_k: int = 5,
        rewrite_query: bool = True,
    ) -> List[Dict]:
        """
        Execute the full retrieval pipeline.

        Args:
            query: User query
            rau_id: Optional RAU ID to filter results
            top_k: Number of final results to return
            rewrite_query: Whether to rewrite the query for better retrieval

        Returns:
            List of top-k most relevant documents
        """
        try:
            logger.info(
                f"Pipeline started: query='{query}', rau_id={rau_id}, top_k={top_k}"
            )

            # Stage 1: Query rewriting (optional)
            if rewrite_query:
                rewritten_query = self.query_rewriter.rewrite(query, rau_id)
            else:
                rewritten_query = query

            # Stage 2: Broad retrieval (get more candidates than needed)
            candidates = self.hybrid_service.search(
                rewritten_query, rau_id, top_k=self.config.top_k_candidates
            )

            logger.info(f"Stage 1: Retrieved {len(candidates)} candidates")

            # Stage 3: Reranking (SKIPPED FOR NOW)
            # TODO: Add cross-encoder reranking when available
            # For now, just use the hybrid search scores

            # Stage 4: Return top-k
            final_results = candidates[:top_k]

            logger.info(f"Pipeline complete: Returning {len(final_results)} results")

            return final_results

        except Exception as e:
            logger.error(f"Retrieval pipeline failed: {e}")
            return []

    def retrieve_process_steps(
        self, query: str, rau_id: str, top_k: int = 5, rewrite_query: bool = True
    ) -> List[Dict]:
        """
        Focused retrieval for process steps/narrative.

        Args:
            query: User query
            rau_id: RAU identifier
            top_k: Number of results to return
            rewrite_query: Whether to rewrite the query

        Returns:
            List of top-k most relevant process steps
        """
        try:
            logger.info(f"Process step retrieval: query='{query}', rau_id={rau_id}")

            # Stage 1: Query rewriting
            if rewrite_query:
                rewritten_query = self.query_rewriter.rewrite(query, rau_id)
            else:
                rewritten_query = query

            # Stage 2: Focused process search
            candidates = self.hybrid_service.search_process_steps(
                rewritten_query, rau_id, top_k=self.config.top_k_candidates
            )

            logger.info(f"Retrieved {len(candidates)} process step candidates")

            # Stage 3: Reranking (SKIPPED)
            # TODO: Add reranking when available

            # Stage 4: Return top-k
            final_results = candidates[:top_k]

            return final_results

        except Exception as e:
            logger.error(f"Process step retrieval failed: {e}")
            return []

    def retrieve_with_context(
        self, query: str, rau_id: Optional[str] = None, top_k: int = 5
    ) -> List[Dict]:
        """
        Retrieve documents with expanded context (small-to-big).

        Args:
            query: User query
            rau_id: Optional RAU ID to filter results
            top_k: Number of results to return

        Returns:
            List of documents with expanded context
        """
        try:
            # First, get the top-k chunks
            chunks = self.retrieve(query, rau_id, top_k)

            # Then, expand each chunk to include surrounding context
            expanded_results = []
            for chunk in chunks:
                doc_with_context = self.hybrid_service.get_with_context(chunk["id"])
                if doc_with_context:
                    expanded_results.append(doc_with_context)
                else:
                    # If we can't expand, just use the original chunk
                    expanded_results.append(chunk)

            return expanded_results

        except Exception as e:
            logger.error(f"Context retrieval failed: {e}")
            return []


# Factory function
def create_retrieval_pipeline(
    llm_client, config: Optional[RetrievalConfig] = None
) -> RetrievalPipeline:
    """
    Create a new retrieval pipeline instance.

    Args:
        llm_client: LLM client for query rewriting
        config: Optional retrieval configuration

    Returns:
        RetrievalPipeline instance
    """
    return RetrievalPipeline(llm_client, config)
