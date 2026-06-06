# skills/structured_embedder.py
"""Embed structured SQL data for semantic search."""

import logging
from typing import List, Dict, Optional
import chromadb
from sentence_transformers import SentenceTransformer
from config import RetrievalConfig

logger = logging.getLogger(__name__)


# ============================================================
# Placeholder SQL Functions
# ============================================================


def get_all_raus() -> List[Dict]:
    """Placeholder - get all RAUs with basic details."""
    # conn = pyodbc.connect(conn_string)
    # cursor.execute("SELECT * FROM RAU")
    # return [dict(row) for row in cursor.fetchall()]
    pass


def get_rau_with_relationships(rau_id: str) -> Dict:
    """Placeholder - get RAU with all related entities."""
    # Returns dict with keys: rau, risks, controls, processes, mcrs
    pass


def get_all_controls() -> List[Dict]:
    """Placeholder - get all controls."""
    pass


def get_control_with_risks(control_id: str) -> Dict:
    """Placeholder - get control with mitigated risks."""
    # Returns dict with keys: control, mitigated_risks
    pass


def get_all_risks() -> List[Dict]:
    """Placeholder - get all risks."""
    pass


def get_risk_with_controls(risk_id: str) -> Dict:
    """Placeholder - get risk with mitigating controls."""
    # Returns dict with keys: risk, mitigating_controls
    pass


# ============================================================
# Entity to Document Converters
# ============================================================


class RAUEmbedder:
    """Converts structured RAU data into searchable text documents."""

    @staticmethod
    def rau_to_document(
        rau: Dict,
        risks: List[Dict],
        controls: List[Dict],
        processes: List[Dict],
        mcrs: List[Dict],
    ) -> str:
        """
        Create a text representation of an RAU with all its related data.
        Uses "FACT:" prefix pattern for atomic searchable statements.

        Args:
            rau: RAU details dictionary
            risks: List of risks associated with the RAU
            controls: List of controls in the RAU
            processes: List of process steps
            mcrs: List of MCRs applicable to the RAU

        Returns:
            Text document representing the RAU
        """
        parts = []

        # Basic RAU info
        parts.append(f"RAU {rau.get('rau_id')}: {rau.get('rau_name')}")
        parts.append(
            f"FACT: This RAU belongs to {rau.get('business_unit')} business unit"
        )
        parts.append(f"FACT: Owner is {rau.get('owner')}")
        parts.append(f"FACT: Description: {rau.get('description')}")
        parts.append(f"FACT: Criticality level is {rau.get('criticality')}")

        if rau.get("service_name"):
            parts.append(f"FACT: Associated with {rau.get('service_name')} service")

        # Risks
        if risks:
            parts.append(f"\nFACT: This RAU has {len(risks)} associated risks")
            for risk in risks:
                parts.append(
                    f"FACT: Risk {risk.get('risk_id')} - {risk.get('risk_name')} "
                    f"(Category: {risk.get('category')}, Rating: {risk.get('inherent_rating')})"
                )

        # Controls
        if controls:
            parts.append(f"\nFACT: This RAU has {len(controls)} controls")
            for control in controls:
                auto_status = "automated" if control.get("is_automated") else "manual"
                parts.append(
                    f"FACT: Control {control.get('control_id')} - {control.get('control_name')} "
                    f"(Type: {control.get('control_type')}, {auto_status}, "
                    f"Frequency: {control.get('frequency')})"
                )

        # Processes
        if processes:
            parts.append(f"\nFACT: This RAU has {len(processes)} process steps")
            for process in processes:
                parts.append(
                    f"FACT: Process {process.get('process_id')} - {process.get('process_name')}"
                )

        # MCRs
        if mcrs:
            parts.append(
                f"\nFACT: This RAU is subject to {len(mcrs)} regulatory requirements"
            )
            for mcr in mcrs:
                parts.append(
                    f"FACT: MCR {mcr.get('mcr_id')} - {mcr.get('mcr_name')} "
                    f"({mcr.get('regulation_name', 'Unknown regulation')})"
                )

        return "\n".join(parts)

    @staticmethod
    def control_to_document(control: Dict, mitigated_risks: List[Dict]) -> str:
        """
        Create a text representation of a control.

        Args:
            control: Control details dictionary
            mitigated_risks: List of risks this control mitigates

        Returns:
            Text document representing the control
        """
        parts = []

        parts.append(
            f"Control {control.get('control_id')}: {control.get('control_name')}"
        )
        parts.append(f"FACT: Description: {control.get('description')}")
        parts.append(f"FACT: Control type is {control.get('control_type')}")

        auto_status = "automated" if control.get("is_automated") else "manual"
        parts.append(f"FACT: This control is {auto_status}")
        parts.append(f"FACT: Execution frequency is {control.get('frequency')}")

        if mitigated_risks:
            parts.append(f"\nFACT: This control mitigates {len(mitigated_risks)} risks")
            for risk in mitigated_risks:
                parts.append(
                    f"FACT: Mitigates risk {risk.get('risk_id')} - {risk.get('risk_name')} "
                    f"(Category: {risk.get('category')})"
                )

        return "\n".join(parts)

    @staticmethod
    def risk_to_document(risk: Dict, mitigating_controls: List[Dict]) -> str:
        """
        Create a text representation of a risk.

        Args:
            risk: Risk details dictionary
            mitigating_controls: List of controls that mitigate this risk

        Returns:
            Text document representing the risk
        """
        parts = []

        parts.append(f"Risk {risk.get('risk_id')}: {risk.get('risk_name')}")
        parts.append(f"FACT: Description: {risk.get('description')}")
        parts.append(f"FACT: Risk category is {risk.get('category')}")
        parts.append(f"FACT: Inherent risk rating is {risk.get('inherent_rating')}")

        if mitigating_controls:
            parts.append(
                f"\nFACT: This risk is mitigated by {len(mitigating_controls)} controls"
            )
            for control in mitigating_controls:
                parts.append(
                    f"FACT: Mitigated by control {control.get('control_id')} - "
                    f"{control.get('control_name')} (Type: {control.get('control_type')})"
                )
        else:
            parts.append("\nFACT: WARNING - This risk has no mitigating controls")

        return "\n".join(parts)


# ============================================================
# Structured Data Store
# ============================================================


class StructuredDataStore:
    """
    Manages embeddings of structured entities (RAUs, controls, risks).
    Uses ChromaDB for storage and retrieval.
    """

    def __init__(self, config: Optional[RetrievalConfig] = None):
        """
        Initialize the structured data store.

        Args:
            config: Retrieval configuration
        """
        self.config = config or RetrievalConfig()
        self.embedder = RAUEmbedder()

        # Initialize embedding model
        self.embedding_model = SentenceTransformer(self.config.embedding_model)

        # Initialize ChromaDB client
        self.chroma_client = chromadb.PersistentClient(
            path=self.config.chroma_persist_dir
        )

        # Create collections for different entity types
        self.rau_collection = self.chroma_client.get_or_create_collection(
            name="raus", metadata={"description": "Risk Assessment Units"}
        )

        self.control_collection = self.chroma_client.get_or_create_collection(
            name="controls", metadata={"description": "Controls"}
        )

        self.risk_collection = self.chroma_client.get_or_create_collection(
            name="risks", metadata={"description": "Risks"}
        )

        logger.info(
            f"StructuredDataStore initialized with model {self.config.embedding_model}"
        )

    def index_all_raus(self) -> int:
        """
        Embed all RAUs with their full context.

        Returns:
            Number of RAUs indexed
        """
        try:
            raus = get_all_raus()
            if not raus:
                logger.warning("No RAUs found to index")
                return 0

            ids = []
            documents = []
            metadatas = []

            for rau in raus:
                rau_id = rau.get("rau_id")
                if not rau_id:
                    continue

                # Get related entities (placeholder - will be empty for now)
                try:
                    related = get_rau_with_relationships(rau_id) or {}
                    risks = related.get("risks", [])
                    controls = related.get("controls", [])
                    processes = related.get("processes", [])
                    mcrs = related.get("mcrs", [])
                except Exception:
                    risks, controls, processes, mcrs = [], [], [], []

                # Convert to document
                document = self.embedder.rau_to_document(
                    rau, risks, controls, processes, mcrs
                )

                ids.append(rau_id)
                documents.append(document)
                metadatas.append(
                    {
                        "entity_type": "rau",
                        "rau_id": rau_id,
                        "rau_name": rau.get("rau_name", ""),
                        "business_unit": rau.get("business_unit", ""),
                        "criticality": rau.get("criticality", ""),
                    }
                )

            if ids:
                self.rau_collection.add(
                    ids=ids, documents=documents, metadatas=metadatas
                )

            logger.info(f"Indexed {len(ids)} RAUs")
            return len(ids)

        except Exception as e:
            logger.error(f"Failed to index RAUs: {e}")
            return 0

    def index_all_controls(self) -> int:
        """
        Embed all controls.

        Returns:
            Number of controls indexed
        """
        try:
            controls = get_all_controls()
            if not controls:
                logger.warning("No controls found to index")
                return 0

            ids = []
            documents = []
            metadatas = []

            for control in controls:
                control_id = control.get("control_id")
                if not control_id:
                    continue

                # Get mitigated risks (placeholder - will be empty for now)
                try:
                    related = get_control_with_risks(control_id) or {}
                    mitigated_risks = related.get("mitigated_risks", [])
                except Exception:
                    mitigated_risks = []

                # Convert to document
                document = self.embedder.control_to_document(control, mitigated_risks)

                ids.append(control_id)
                documents.append(document)
                metadatas.append(
                    {
                        "entity_type": "control",
                        "control_id": control_id,
                        "control_name": control.get("control_name", ""),
                        "control_type": control.get("control_type", ""),
                        "is_automated": control.get("is_automated", False),
                    }
                )

            if ids:
                self.control_collection.add(
                    ids=ids, documents=documents, metadatas=metadatas
                )

            logger.info(f"Indexed {len(ids)} controls")
            return len(ids)

        except Exception as e:
            logger.error(f"Failed to index controls: {e}")
            return 0

    def index_all_risks(self) -> int:
        """
        Embed all risks.

        Returns:
            Number of risks indexed
        """
        try:
            risks = get_all_risks()
            if not risks:
                logger.warning("No risks found to index")
                return 0

            ids = []
            documents = []
            metadatas = []

            for risk in risks:
                risk_id = risk.get("risk_id")
                if not risk_id:
                    continue

                # Get mitigating controls (placeholder - will be empty for now)
                try:
                    related = get_risk_with_controls(risk_id) or {}
                    mitigating_controls = related.get("mitigating_controls", [])
                except Exception:
                    mitigating_controls = []

                # Convert to document
                document = self.embedder.risk_to_document(risk, mitigating_controls)

                ids.append(risk_id)
                documents.append(document)
                metadatas.append(
                    {
                        "entity_type": "risk",
                        "risk_id": risk_id,
                        "risk_name": risk.get("risk_name", ""),
                        "category": risk.get("category", ""),
                        "inherent_rating": risk.get("inherent_rating", ""),
                    }
                )

            if ids:
                self.risk_collection.add(
                    ids=ids, documents=documents, metadatas=metadatas
                )

            logger.info(f"Indexed {len(ids)} risks")
            return len(ids)

        except Exception as e:
            logger.error(f"Failed to index risks: {e}")
            return 0

    def search_similar_raus(self, query: str, top_k: int = 5) -> List[Dict]:
        """
        Find RAUs semantically similar to query.

        Args:
            query: Search query
            top_k: Number of results to return

        Returns:
            List of similar RAUs with id, text, score, metadata
        """
        try:
            results = self.rau_collection.query(query_texts=[query], n_results=top_k)

            formatted_results = []
            if results["ids"] and results["ids"][0]:
                for i in range(len(results["ids"][0])):
                    formatted_results.append(
                        {
                            "id": results["ids"][0][i],
                            "text": results["documents"][0][i],
                            "score": 1.0 - results["distances"][0][i],
                            "metadata": results["metadatas"][0][i],
                        }
                    )

            return formatted_results

        except Exception as e:
            logger.error(f"RAU search failed: {e}")
            return []

    def search_similar_controls(self, query: str, top_k: int = 5) -> List[Dict]:
        """
        Find controls semantically similar to query.

        Args:
            query: Search query
            top_k: Number of results to return

        Returns:
            List of similar controls with id, text, score, metadata
        """
        try:
            results = self.control_collection.query(
                query_texts=[query], n_results=top_k
            )

            formatted_results = []
            if results["ids"] and results["ids"][0]:
                for i in range(len(results["ids"][0])):
                    formatted_results.append(
                        {
                            "id": results["ids"][0][i],
                            "text": results["documents"][0][i],
                            "score": 1.0 - results["distances"][0][i],
                            "metadata": results["metadatas"][0][i],
                        }
                    )

            return formatted_results

        except Exception as e:
            logger.error(f"Control search failed: {e}")
            return []

    def search_similar_risks(self, query: str, top_k: int = 5) -> List[Dict]:
        """
        Find risks semantically similar to query.

        Args:
            query: Search query
            top_k: Number of results to return

        Returns:
            List of similar risks with id, text, score, metadata
        """
        try:
            results = self.risk_collection.query(query_texts=[query], n_results=top_k)

            formatted_results = []
            if results["ids"] and results["ids"][0]:
                for i in range(len(results["ids"][0])):
                    formatted_results.append(
                        {
                            "id": results["ids"][0][i],
                            "text": results["documents"][0][i],
                            "score": 1.0 - results["distances"][0][i],
                            "metadata": results["metadatas"][0][i],
                        }
                    )

            return formatted_results

        except Exception as e:
            logger.error(f"Risk search failed: {e}")
            return []


# Singleton instance
_structured_store = None


def get_structured_store(
    config: Optional[RetrievalConfig] = None,
) -> StructuredDataStore:
    """Get or create the structured data store instance."""
    global _structured_store
    if _structured_store is None:
        _structured_store = StructuredDataStore(config)
    return _structured_store
