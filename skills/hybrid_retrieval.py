# skills/hybrid_retrieval.py
"""Hybrid retrieval combining SQL, BM25, and vector search."""

import logging
from typing import List, Dict, Optional
from rank_bm25 import BM25Okapi
from config import RetrievalConfig
from skills.process_indexer import get_process_indexer
from skills.structured_embedder import get_structured_store
from skills.retrieval import (
    get_rau_details,
    get_rau_risks,
    get_rau_controls,
)

logger = logging.getLogger(__name__)


class HybridRetrievalService:
    """
    Combines SQL retrieval, BM25 keyword search, and vector semantic search.
    Uses Reciprocal Rank Fusion to merge results from all three sources.
    """

    def __init__(self, config: Optional[RetrievalConfig] = None):
        """
        Initialize the hybrid retrieval service.

        Args:
            config: Retrieval configuration
        """
        self.config = config or RetrievalConfig()

        # Get component services
        self.process_indexer = get_process_indexer(config)
        self.structured_store = get_structured_store(config)

        # BM25 index (built on demand)
        self.bm25_index = None
        self.bm25_documents = None

        logger.info("HybridRetrievalService initialized")

    def search(
        self, query: str, rau_id: Optional[str] = None, top_k: int = 10
    ) -> List[Dict]:
        """
        General search across all sources using hybrid retrieval.

        Args:
            query: Search query
            rau_id: Optional RAU ID to filter results
            top_k: Number of results to return

        Returns:
            List of search results with id, text, score, metadata
        """
        try:
            # Get results from each source
            vector_results = self._vector_search(query, rau_id, top_k * 3)
            bm25_results = self._bm25_search(query, rau_id, top_k * 3)
            sql_results = self._sql_search(query, rau_id)

            # Merge using Reciprocal Rank Fusion
            merged_results = self._reciprocal_rank_fusion(
                [vector_results, bm25_results, sql_results], top_k
            )

            logger.info(
                f"Hybrid search returned {len(merged_results)} results "
                f"(vector: {len(vector_results)}, bm25: {len(bm25_results)}, "
                f"sql: {len(sql_results)})"
            )

            return merged_results

        except Exception as e:
            logger.error(f"Hybrid search failed: {e}")
            return []

    def search_process_steps(
        self, query: str, rau_id: str, top_k: int = 10
    ) -> List[Dict]:
        """
        Focused search on process narrative/steps.

        Args:
            query: Search query
            rau_id: RAU identifier
            top_k: Number of results to return

        Returns:
            List of search results with id, text, score, metadata
        """
        try:
            # Get vector results from process indexer
            vector_results = self.process_indexer.search(query, rau_id, top_k * 2)

            # Get BM25 results from process text
            bm25_results = self._bm25_search_processes(query, rau_id, top_k * 2)

            # Merge using RRF
            merged_results = self._reciprocal_rank_fusion(
                [vector_results, bm25_results], top_k
            )

            return merged_results

        except Exception as e:
            logger.error(f"Process step search failed: {e}")
            return []

    def get_with_context(self, doc_id: str) -> Optional[Dict]:
        """
        Returns the full context for a found chunk (small-to-big retrieval).

        Args:
            doc_id: Document ID from search results

        Returns:
            Document with full context or None
        """
        try:
            # Parse doc_id to determine source
            if doc_id.startswith("RAU-"):
                # Try to get from process indexer
                parts = doc_id.split("_")
                if len(parts) >= 2:
                    rau_id = parts[0]
                    # Get full process model for context
                    full_process = self.process_indexer.get_full_process(rau_id)
                    if full_process:
                        return {
                            "id": doc_id,
                            "text": "\n\n".join(
                                [chunk["text"] for chunk in full_process]
                            ),
                            "metadata": {"type": "full_process", "rau_id": rau_id},
                            "chunks": full_process,
                        }

            # If we can't expand, just return None
            logger.warning(f"Could not expand context for doc_id: {doc_id}")
            return None

        except Exception as e:
            logger.error(f"Failed to get context for {doc_id}: {e}")
            return None

    def _vector_search(
        self, query: str, rau_id: Optional[str], top_k: int
    ) -> List[Dict]:
        """Semantic search using vector embeddings."""
        try:
            # Search process models
            process_results = self.process_indexer.search(query, rau_id, top_k // 2)

            # Search structured entities
            rau_results = self.structured_store.search_similar_raus(query, top_k // 4)
            control_results = self.structured_store.search_similar_controls(
                query, top_k // 4
            )

            # Combine and limit
            all_results = process_results + rau_results + control_results

            # Filter by RAU ID if specified
            if rau_id:
                all_results = [
                    r
                    for r in all_results
                    if r.get("metadata", {}).get("rau_id") == rau_id
                ]

            return all_results[:top_k]

        except Exception as e:
            logger.error(f"Vector search failed: {e}")
            return []

    def _bm25_search(self, query: str, rau_id: Optional[str], top_k: int) -> List[Dict]:
        """Keyword search using BM25 on process text."""
        try:
            # For now, delegate to process-specific BM25
            return self._bm25_search_processes(query, rau_id, top_k)

        except Exception as e:
            logger.error(f"BM25 search failed: {e}")
            return []

    def _bm25_search_processes(
        self, query: str, rau_id: Optional[str], top_k: int
    ) -> List[Dict]:
        """BM25 search on process model text."""
        try:
            # Get all process chunks for the RAU
            if rau_id:
                documents = self.process_indexer.get_full_process(rau_id)
            else:
                # This would need to get all process models
                # For now, return empty
                logger.warning("BM25 search without RAU ID not yet implemented")
                return []

            if not documents:
                return []

            # Prepare corpus for BM25
            corpus = [doc["text"] for doc in documents]
            tokenized_corpus = [doc.lower().split() for doc in corpus]

            # Build BM25 index
            bm25 = BM25Okapi(tokenized_corpus)

            # Search
            tokenized_query = query.lower().split()
            scores = bm25.get_scores(tokenized_query)

            # Get top-k results
            top_indices = sorted(
                range(len(scores)), key=lambda i: scores[i], reverse=True
            )[:top_k]

            results = []
            for idx in top_indices:
                if scores[idx] > 0:  # Only include non-zero scores
                    results.append(
                        {
                            "id": documents[idx]["id"],
                            "text": documents[idx]["text"],
                            "score": float(scores[idx]),
                            "metadata": documents[idx]["metadata"],
                        }
                    )

            return results

        except Exception as e:
            logger.error(f"BM25 process search failed: {e}")
            return []

    def _sql_search(self, query: str, rau_id: Optional[str]) -> List[Dict]:
        """
        SQL-based retrieval for exact entity matches.
        Returns structured data converted to searchable documents.
        """
        results = []

        try:
            if not rau_id:
                return []

            # Get RAU details
            rau_details = get_rau_details(rau_id)
            if rau_details:
                # Convert RAU details to a document-like format
                text = f"RAU {rau_id}: {rau_details.get('rau_name', '')}\n"
                text += f"Description: {rau_details.get('description', '')}"

                results.append(
                    {
                        "id": f"sql_{rau_id}",
                        "text": text,
                        "score": 1.0,  # Exact match gets high score
                        "metadata": {
                            "source": "sql",
                            "entity_type": "rau",
                            "rau_id": rau_id,
                        },
                    }
                )

            # Get risks
            risks = get_rau_risks(rau_id)
            if risks:
                for risk in risks[:5]:  # Limit to top 5
                    text = f"Risk {risk.get('risk_id')}: {risk.get('risk_name', '')}\n"
                    text += f"Description: {risk.get('description', '')}"

                    results.append(
                        {
                            "id": f"sql_{risk.get('risk_id')}",
                            "text": text,
                            "score": 0.9,
                            "metadata": {
                                "source": "sql",
                                "entity_type": "risk",
                                "rau_id": rau_id,
                            },
                        }
                    )

            # Get controls
            controls = get_rau_controls(rau_id)
            if controls:
                for control in controls[:5]:  # Limit to top 5
                    text = f"Control {control.get('control_id')}: {control.get('control_name', '')}\n"
                    text += f"Description: {control.get('description', '')}"

                    results.append(
                        {
                            "id": f"sql_{control.get('control_id')}",
                            "text": text,
                            "score": 0.9,
                            "metadata": {
                                "source": "sql",
                                "entity_type": "control",
                                "rau_id": rau_id,
                            },
                        }
                    )

        except Exception as e:
            logger.error(f"SQL search failed: {e}")

        return results

    def _reciprocal_rank_fusion(
        self, result_lists: List[List[Dict]], top_k: int
    ) -> List[Dict]:
        """
        Merge multiple ranked lists using Reciprocal Rank Fusion.

        Args:
            result_lists: List of ranked result lists
            top_k: Number of final results to return

        Returns:
            Merged and re-ranked results
        """
        # RRF constant (typically 60)
        k = 60

        # Calculate RRF score for each document
        doc_scores = {}
        doc_data = {}

        for results in result_lists:
            for rank, doc in enumerate(results, 1):
                doc_id = doc["id"]

                # Calculate RRF score: 1 / (k + rank)
                rrf_score = 1.0 / (k + rank)

                if doc_id in doc_scores:
                    doc_scores[doc_id] += rrf_score
                else:
                    doc_scores[doc_id] = rrf_score
                    doc_data[doc_id] = doc

        # Sort by RRF score
        sorted_doc_ids = sorted(
            doc_scores.keys(), key=lambda x: doc_scores[x], reverse=True
        )

        # Build final result list
        merged_results = []
        for doc_id in sorted_doc_ids[:top_k]:
            doc = doc_data[doc_id].copy()
            doc["score"] = doc_scores[doc_id]  # Replace with RRF score
            merged_results.append(doc)

        return merged_results


# Singleton instance
_hybrid_service = None


def get_hybrid_service(
    config: Optional[RetrievalConfig] = None,
) -> HybridRetrievalService:
    """Get or create the hybrid retrieval service instance."""
    global _hybrid_service
    if _hybrid_service is None:
        _hybrid_service = HybridRetrievalService(config)
    return _hybrid_service
