# config.py
"""Configuration for the retrieval system."""

import os
from dataclasses import dataclass
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


@dataclass
class DatabaseConfig:
    """Database connection configuration."""

    server: str = os.getenv("DB_SERVER", "localhost")
    database: str = os.getenv("DB_DATABASE", "GRC_Copilot")
    driver: str = os.getenv("DB_DRIVER", "{ODBC Driver 18 for SQL Server}")
    trusted_connection: bool = (
        os.getenv("DB_TRUSTED_CONNECTION", "False").lower() == "true"
    )
    username: str = os.getenv("DB_USERNAME", None)
    password: str = os.getenv("DB_PASSWORD", None)
    trust_server_certificate: bool = (
        os.getenv("DB_TRUST_SERVER_CERTIFICATE", "True").lower() == "true"
    )
    connection_timeout: int = int(os.getenv("DB_CONNECTION_TIMEOUT", "30"))
    query_timeout: int = int(os.getenv("DB_QUERY_TIMEOUT", "60"))


@dataclass
class RetrievalConfig:
    """Configuration for hybrid retrieval system."""

    # ChromaDB settings
    chroma_persist_dir: str = "./data/vector"

    # Model settings
    embedding_model: str = "all-MiniLM-L6-v2"
    cross_encoder_model: str = (
        "cross-encoder/ms-marco-MiniLM-L-6-v2"  # Currently unused
    )

    # BM25 settings
    bm25_k1: float = 1.5
    bm25_b: float = 0.75

    # Hybrid search settings
    hybrid_alpha: float = 0.7  # Weight for semantic search (1-alpha for BM25)

    # Retrieval settings
    top_k_candidates: int = 50  # Number of candidates in stage 1
    top_k_final: int = 10  # Final number of results to return

    # Data paths
    process_models_dir: str = "./data/process_models"
    graph_data_dir: str = "./data/graph"
