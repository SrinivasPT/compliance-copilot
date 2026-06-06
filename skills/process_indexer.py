# skills/process_indexer.py
"""Index process model markdown files for semantic search."""

import logging
import os
import re
from typing import List, Dict, Optional
import chromadb
from sentence_transformers import SentenceTransformer
from config import RetrievalConfig

logger = logging.getLogger(__name__)


class ProcessModelIndexer:
    """
    Indexes process model markdown files into ChromaDB.
    Chunks by heading sections and creates contextual embeddings.
    """

    def __init__(self, config: Optional[RetrievalConfig] = None):
        """
        Initialize the process model indexer.

        Args:
            config: Retrieval configuration
        """
        self.config = config or RetrievalConfig()

        # Initialize embedding model
        self.embedding_model = SentenceTransformer(self.config.embedding_model)

        # Initialize ChromaDB client
        self.chroma_client = chromadb.PersistentClient(
            path=self.config.chroma_persist_dir
        )

        # Get or create collection for process models
        self.collection = self.chroma_client.get_or_create_collection(
            name="process_models",
            metadata={"description": "Process model markdown documents"},
        )

        logger.info(
            f"ProcessModelIndexer initialized with model {self.config.embedding_model}"
        )

    def index_process_model(self, rau_id: str, md_content: str) -> int:
        """
        Index a process model markdown file.

        Args:
            rau_id: RAU identifier
            md_content: Markdown content of the process model

        Returns:
            Number of chunks indexed
        """
        try:
            # Parse markdown into chunks by heading
            chunks = self._chunk_by_heading(md_content, rau_id)

            if not chunks:
                logger.warning(f"No chunks extracted from {rau_id} process model")
                return 0

            # Create contextual chunks (prepend document context)
            contextual_chunks = self._create_contextual_chunks(chunks, rau_id)

            # Prepare data for ChromaDB
            ids = [f"{rau_id}_{i}" for i in range(len(contextual_chunks))]
            documents = [chunk["text"] for chunk in contextual_chunks]
            metadatas = [chunk["metadata"] for chunk in contextual_chunks]

            # Add to ChromaDB
            self.collection.add(ids=ids, documents=documents, metadatas=metadatas)

            logger.info(f"Indexed {len(chunks)} chunks for {rau_id}")
            return len(chunks)

        except Exception as e:
            logger.error(f"Failed to index process model for {rau_id}: {e}")
            return 0

    def _chunk_by_heading(self, md_content: str, rau_id: str) -> List[Dict]:
        """
        Split markdown by headings, preserving heading context.

        Args:
            md_content: Markdown content
            rau_id: RAU identifier

        Returns:
            List of chunks with heading metadata
        """
        chunks = []
        lines = md_content.split("\n")

        current_heading = ""
        current_content = []
        heading_level = 0
        step_number = None

        for line in lines:
            # Check if line is a heading
            heading_match = re.match(r"^(#{1,6})\s+(.+)$", line)

            if heading_match:
                # Save previous section if it has content
                if current_content:
                    chunks.append(
                        {
                            "heading": current_heading,
                            "content": "\n".join(current_content).strip(),
                            "level": heading_level,
                            "step_number": step_number,
                        }
                    )

                # Start new section
                heading_level = len(heading_match.group(1))
                current_heading = heading_match.group(2).strip()
                current_content = []

                # Extract step number if present
                step_match = re.search(r"step\s+(\d+)", current_heading, re.IGNORECASE)
                step_number = int(step_match.group(1)) if step_match else None

            else:
                current_content.append(line)

        # Add final section
        if current_content:
            chunks.append(
                {
                    "heading": current_heading,
                    "content": "\n".join(current_content).strip(),
                    "level": heading_level,
                    "step_number": step_number,
                }
            )

        return chunks

    def _create_contextual_chunks(self, chunks: List[Dict], rau_id: str) -> List[Dict]:
        """
        Create contextual chunks by prepending document context.

        Args:
            chunks: List of chunks from _chunk_by_heading
            rau_id: RAU identifier

        Returns:
            List of contextual chunks ready for embedding
        """
        contextual_chunks = []

        for chunk in chunks:
            # Build contextual text
            context_prefix = f"RAU {rau_id}"
            if chunk["heading"]:
                context_prefix += f" - {chunk['heading']}"

            contextual_text = f"{context_prefix}\n\n{chunk['content']}"

            # Build metadata
            metadata = {
                "rau_id": rau_id,
                "heading": chunk["heading"],
                "level": chunk["level"],
                "chunk_type": "process_step",
            }

            if chunk["step_number"] is not None:
                metadata["step_number"] = chunk["step_number"]

            contextual_chunks.append({"text": contextual_text, "metadata": metadata})

        return contextual_chunks

    def index_all_from_directory(
        self, base_path: Optional[str] = None
    ) -> Dict[str, int]:
        """
        Index all markdown files from a directory.
        Expected filename format: RAU-{id}.md

        Args:
            base_path: Directory containing markdown files

        Returns:
            Dictionary mapping RAU IDs to number of chunks indexed
        """
        base_path = base_path or self.config.process_models_dir

        if not os.path.exists(base_path):
            logger.warning(f"Process models directory not found: {base_path}")
            return {}

        results = {}

        for filename in os.listdir(base_path):
            if not filename.endswith(".md"):
                continue

            # Extract RAU ID from filename
            rau_match = re.match(r"RAU-(\d+)\.md", filename)
            if not rau_match:
                logger.warning(f"Skipping file with unexpected format: {filename}")
                continue

            rau_id = f"RAU-{rau_match.group(1)}"

            # Read and index file
            filepath = os.path.join(base_path, filename)
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    md_content = f.read()

                num_chunks = self.index_process_model(rau_id, md_content)
                results[rau_id] = num_chunks

            except Exception as e:
                logger.error(f"Failed to read {filename}: {e}")
                results[rau_id] = 0

        logger.info(f"Indexed {len(results)} process models from {base_path}")
        return results

    def search(
        self, query: str, rau_id: Optional[str] = None, top_k: int = 10
    ) -> List[Dict]:
        """
        Semantic search across process models.

        Args:
            query: Search query
            rau_id: Optional RAU ID to filter results
            top_k: Number of results to return

        Returns:
            List of search results with id, text, score, metadata
        """
        try:
            # Build where clause for filtering
            where = {"rau_id": rau_id} if rau_id else None

            # Query ChromaDB
            results = self.collection.query(
                query_texts=[query], n_results=top_k, where=where
            )

            # Format results
            formatted_results = []
            if results["ids"] and results["ids"][0]:
                for i in range(len(results["ids"][0])):
                    formatted_results.append(
                        {
                            "id": results["ids"][0][i],
                            "text": results["documents"][0][i],
                            "score": 1.0
                            - results["distances"][0][
                                i
                            ],  # Convert distance to similarity
                            "metadata": results["metadatas"][0][i],
                        }
                    )

            return formatted_results

        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []

    def get_step_by_number(self, rau_id: str, step_number: int) -> Optional[Dict]:
        """
        Retrieve a specific process step by number.

        Args:
            rau_id: RAU identifier
            step_number: Step number to retrieve

        Returns:
            Step document or None if not found
        """
        try:
            results = self.collection.get(
                where={"rau_id": rau_id, "step_number": step_number}
            )

            if results["ids"]:
                return {
                    "id": results["ids"][0],
                    "text": results["documents"][0],
                    "metadata": results["metadatas"][0],
                }

            return None

        except Exception as e:
            logger.error(f"Failed to get step {step_number} for {rau_id}: {e}")
            return None

    def get_full_process(self, rau_id: str) -> List[Dict]:
        """
        Retrieve the complete process model for a RAU.

        Args:
            rau_id: RAU identifier

        Returns:
            List of all chunks for the RAU, sorted by step number
        """
        try:
            results = self.collection.get(where={"rau_id": rau_id})

            if not results["ids"]:
                return []

            # Format and sort results
            formatted_results = []
            for i in range(len(results["ids"])):
                formatted_results.append(
                    {
                        "id": results["ids"][i],
                        "text": results["documents"][i],
                        "metadata": results["metadatas"][i],
                    }
                )

            # Sort by step number if available
            formatted_results.sort(key=lambda x: x["metadata"].get("step_number", 999))

            return formatted_results

        except Exception as e:
            logger.error(f"Failed to get full process for {rau_id}: {e}")
            return []


# Singleton instance
_process_indexer = None


def get_process_indexer(
    config: Optional[RetrievalConfig] = None,
) -> ProcessModelIndexer:
    """Get or create the process indexer instance."""
    global _process_indexer
    if _process_indexer is None:
        _process_indexer = ProcessModelIndexer(config)
    return _process_indexer
