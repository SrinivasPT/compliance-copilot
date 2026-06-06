# skills/retrieval.py

"""
Retrieval skills with targeted query support.
Each function fetches ONLY what's needed.
Uses SQL Server via pyodbc for all structured data retrieval.
"""

import pyodbc
import logging
from typing import Dict, List, Optional, Any
from contextlib import contextmanager
from config import DatabaseConfig

logger = logging.getLogger(__name__)


# ============================================================
# CONNECTION MANAGEMENT
# ============================================================


class ConnectionPool:
    """
    Simple connection manager for SQL Server.
    Creates new connections as needed - can be upgraded to a pool later.
    """

    def __init__(self, config: DatabaseConfig = None):
        self.config = config or DatabaseConfig()
        self._conn_string = self._build_connection_string()

    def _build_connection_string(self) -> str:
        """Build connection string from config."""
        parts = [
            f"DRIVER={self.config.driver}",
            f"SERVER={self.config.server}",
            f"DATABASE={self.config.database}",
        ]

        if self.config.trusted_connection:
            parts.append("Trusted_Connection=yes")
        else:
            parts.append(f"UID={self.config.username}")
            parts.append(f"PWD={self.config.password}")

        if self.config.trust_server_certificate:
            parts.append("TrustServerCertificate=yes")

        parts.append(f"Connection Timeout={self.config.connection_timeout}")

        return ";".join(parts)

    @contextmanager
    def get_connection(self):
        """Get a database connection with automatic cleanup."""
        conn = None
        try:
            conn = pyodbc.connect(self._conn_string)
            conn.timeout = self.config.query_timeout
            yield conn
        except pyodbc.Error as e:
            logger.error(f"Database connection error: {e}")
            raise
        finally:
            if conn:
                try:
                    conn.close()
                except Exception:
                    pass

    def execute_query(self, query: str, params: tuple = None) -> List[Dict[str, Any]]:
        """Execute a query and return results as list of dicts."""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                if params:
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)

                columns = (
                    [col[0] for col in cursor.description] if cursor.description else []
                )
                rows = []
                for row in cursor.fetchall():
                    rows.append(dict(zip(columns, row)))

                return rows
        except pyodbc.Error as e:
            logger.error(f"Query execution error: {e}")
            logger.debug(f"Query: {query[:200]}...")
            return []

    def execute_scalar(self, query: str, params: tuple = None) -> Optional[Any]:
        """Execute a query and return a single value."""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                if params:
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)

                row = cursor.fetchone()
                return row[0] if row else None
        except pyodbc.Error as e:
            logger.error(f"Scalar query error: {e}")
            return None


# ============================================================
# GLOBAL CONNECTION POOL
# ============================================================

_pool: Optional[ConnectionPool] = None


def init_connection_pool(config: DatabaseConfig = None):
    """Initialize the global connection pool."""
    global _pool
    _pool = ConnectionPool(config)


def get_pool() -> ConnectionPool:
    """Get the global connection pool."""
    global _pool
    if _pool is None:
        _pool = ConnectionPool()
    return _pool


# ============================================================
# RAU DETAILS
# ============================================================


def get_rau_details(rau_id: str) -> Optional[Dict[str, Any]]:
    """Basic RAU metadata - always fetched, always lightweight."""
    pool = get_pool()
    rows = pool.execute_query(
        """
        SELECT rau_id, rau_name, business_unit, owner, description,
               criticality, service_name, created_date, updated_date
        FROM RAU
        WHERE rau_id = ?
        """,
        (rau_id,),
    )
    return rows[0] if rows else None


def get_all_raus() -> List[Dict[str, Any]]:
    """Get all RAUs (for indexing/search)."""
    pool = get_pool()
    return pool.execute_query(
        """
        SELECT rau_id, rau_name, business_unit, owner, description,
               criticality, service_name
        FROM RAU
        ORDER BY criticality DESC, rau_name
        """
    )


def search_raus_by_name(keyword: str, limit: int = 20) -> List[Dict[str, Any]]:
    """Search RAUs by name or description."""
    pool = get_pool()
    return pool.execute_query(
        """
        SELECT TOP (?) rau_id, rau_name, business_unit, owner,
               description, criticality, service_name
        FROM RAU
        WHERE rau_name LIKE ? OR description LIKE ?
        ORDER BY
            CASE criticality
                WHEN 'High' THEN 1
                WHEN 'Medium' THEN 2
                WHEN 'Low' THEN 3
            END,
            rau_name
        """,
        (limit, f"%{keyword}%", f"%{keyword}%"),
    )


# ============================================================
# RISK QUERIES
# ============================================================


def get_rau_risks(rau_id: str, limit: int = None) -> List[Dict[str, Any]]:
    """Fetch risks for an RAU, optionally limited."""
    pool = get_pool()
    query = """
        SELECT r.risk_id, r.risk_name, r.description, r.category, r.inherent_rating
        FROM Risk r
        INNER JOIN RAU_Risk rr ON r.risk_id = rr.risk_id
        WHERE rr.rau_id = ?
        ORDER BY
            CASE r.inherent_rating
                WHEN 'High' THEN 1
                WHEN 'Medium' THEN 2
                WHEN 'Low' THEN 3
            END,
            r.risk_name
    """

    if limit:
        query = f"SELECT TOP ({limit}) * FROM ({query}) AS sub"

    return pool.execute_query(query, (rau_id,))


def get_risk_details(risk_id: str) -> Optional[Dict[str, Any]]:
    """Get details for a specific risk."""
    pool = get_pool()
    rows = pool.execute_query(
        """
        SELECT risk_id, risk_name, description, category, inherent_rating
        FROM Risk
        WHERE risk_id = ?
        """,
        (risk_id,),
    )
    return rows[0] if rows else None


def get_all_risks() -> List[Dict[str, Any]]:
    """Get all risks (for indexing)."""
    pool = get_pool()
    return pool.execute_query(
        """
        SELECT risk_id, risk_name, description, category, inherent_rating
        FROM Risk
        ORDER BY category, risk_name
        """
    )


def get_risks_by_category(category: str) -> List[Dict[str, Any]]:
    """Get risks filtered by category."""
    pool = get_pool()
    return pool.execute_query(
        """
        SELECT risk_id, risk_name, description, category, inherent_rating
        FROM Risk
        WHERE category = ?
        ORDER BY inherent_rating DESC
        """,
        (category,),
    )


# ============================================================
# CONTROL QUERIES
# ============================================================


def get_rau_controls(rau_id: str, limit: int = None) -> List[Dict[str, Any]]:
    """Fetch controls for an RAU with mitigated risks."""
    pool = get_pool()
    query = """
        SELECT
            c.control_id, c.control_name, c.description,
            c.control_type, c.is_automated, c.frequency,
            STRING_AGG(cr.risk_id, ', ') AS mitigated_risk_ids
        FROM Control c
        INNER JOIN RAU_Control rc ON c.control_id = rc.control_id
        LEFT JOIN Control_Risk cr ON c.control_id = cr.control_id
        WHERE rc.rau_id = ?
        GROUP BY c.control_id, c.control_name, c.description,
                 c.control_type, c.is_automated, c.frequency
        ORDER BY
            CASE c.control_type
                WHEN 'Preventive' THEN 1
                WHEN 'Detective' THEN 2
                WHEN 'Corrective' THEN 3
            END,
            c.control_name
    """

    if limit:
        query = f"SELECT TOP ({limit}) * FROM ({query}) AS sub"

    rows = pool.execute_query(query, (rau_id,))

    # Parse mitigated_risk_ids into list
    for row in rows:
        if row.get("mitigated_risk_ids"):
            row["mitigates"] = [
                r.strip() for r in row["mitigated_risk_ids"].split(",") if r.strip()
            ]
        else:
            row["mitigates"] = []

    return rows


def get_control_details(control_id: str) -> Optional[Dict[str, Any]]:
    """Get details for a specific control with risks it mitigates."""
    pool = get_pool()
    rows = pool.execute_query(
        """
        SELECT
            c.control_id, c.control_name, c.description,
            c.control_type, c.is_automated, c.frequency,
            STRING_AGG(cr.risk_id, ', ') AS mitigated_risk_ids
        FROM Control c
        LEFT JOIN Control_Risk cr ON c.control_id = cr.control_id
        WHERE c.control_id = ?
        GROUP BY c.control_id, c.control_name, c.description,
                 c.control_type, c.is_automated, c.frequency
        """,
        (control_id,),
    )

    if rows:
        row = rows[0]
        if row.get("mitigated_risk_ids"):
            row["mitigates"] = [
                r.strip() for r in row["mitigated_risk_ids"].split(",") if r.strip()
            ]
        else:
            row["mitigates"] = []
        return row

    return None


def get_all_controls() -> List[Dict[str, Any]]:
    """Get all controls (for indexing)."""
    pool = get_pool()
    return pool.execute_query(
        """
        SELECT control_id, control_name, description, control_type,
               is_automated, frequency
        FROM Control
        ORDER BY control_type, control_name
        """
    )


def get_controls_for_risk(rau_id: str, risk_id: str) -> List[Dict[str, Any]]:
    """Fetch only controls that mitigate a specific risk AND belong to this RAU."""
    pool = get_pool()
    return pool.execute_query(
        """
        SELECT
            c.control_id, c.control_name, c.description,
            c.control_type, c.is_automated, c.frequency
        FROM Control c
        INNER JOIN Control_Risk cr ON c.control_id = cr.control_id
        INNER JOIN RAU_Control rc ON c.control_id = rc.control_id
        WHERE cr.risk_id = ? AND rc.rau_id = ?
        ORDER BY c.control_type, c.control_name
        """,
        (risk_id, rau_id),
    )


def get_controls_by_type(control_type: str) -> List[Dict[str, Any]]:
    """Get controls filtered by type (Preventive, Detective, Corrective)."""
    pool = get_pool()
    return pool.execute_query(
        """
        SELECT control_id, control_name, description, control_type,
               is_automated, frequency
        FROM Control
        WHERE control_type = ?
        ORDER BY control_name
        """,
        (control_type,),
    )


# ============================================================
# PROCESS QUERIES
# ============================================================


def get_rau_processes(rau_id: str) -> List[Dict[str, Any]]:
    """Fetch all processes for an RAU."""
    pool = get_pool()
    return pool.execute_query(
        """
        SELECT p.process_id, p.process_name, p.description, p.service_id
        FROM Process p
        INNER JOIN RAU_Process rp ON p.process_id = rp.process_id
        WHERE rp.rau_id = ?
        ORDER BY p.process_name
        """,
        (rau_id,),
    )


def get_rau_process_steps(rau_id: str) -> List[Dict[str, Any]]:
    """
    Fetch all process steps for an RAU from the ProcessStep table.
    These are extracted from the process model markdown files.
    """
    pool = get_pool()
    return pool.execute_query(
        """
        SELECT ps.step_id, ps.step_number, ps.step_name, ps.description,
               ps.heading_context, ps.input_from_rau, ps.handoff_to_rau,
               ps.system_used, ps.third_party_involved,
               ps.control_ids, ps.risk_ids,
               ps.estimated_duration, ps.sla_requirement
        FROM ProcessStep ps
        WHERE ps.rau_id = ?
        ORDER BY ps.step_number
        """,
        (rau_id,),
    )


def get_rau_process_step(rau_id: str, step_number: int) -> List[Dict[str, Any]]:
    """Fetch a single process step by number."""
    pool = get_pool()
    return pool.execute_query(
        """
        SELECT ps.step_id, ps.step_number, ps.step_name, ps.description,
               ps.heading_context, ps.input_from_rau, ps.handoff_to_rau,
               ps.system_used, ps.third_party_involved,
               ps.control_ids, ps.risk_ids,
               ps.estimated_duration, ps.sla_requirement
        FROM ProcessStep ps
        WHERE ps.rau_id = ? AND ps.step_number = ?
        ORDER BY ps.step_number
        """,
        (rau_id, step_number),
    )


def get_process_model(rau_id: str) -> Optional[Dict[str, Any]]:
    """Get the latest active process model for an RAU."""
    pool = get_pool()
    rows = pool.execute_query(
        """
        SELECT TOP 1 model_id, rau_id, version, file_path, file_hash,
               status, content_text, last_updated
        FROM ProcessModel
        WHERE rau_id = ? AND status = 'Active'
        ORDER BY last_updated DESC
        """,
        (rau_id,),
    )
    return rows[0] if rows else None


def get_all_process_models() -> List[Dict[str, Any]]:
    """Get all active process models (for indexing)."""
    pool = get_pool()
    return pool.execute_query(
        """
        SELECT model_id, rau_id, version, file_path, file_hash,
               status, content_text, last_updated
        FROM ProcessModel
        WHERE status = 'Active'
        ORDER BY rau_id
        """
    )


def get_process_step_by_id(step_id: int) -> Optional[Dict[str, Any]]:
    """Get a process step by its ID."""
    pool = get_pool()
    rows = pool.execute_query(
        """
        SELECT step_id, model_id, rau_id, step_number, step_name,
               description, heading_context, input_from_rau, handoff_to_rau,
               system_used, third_party_involved, control_ids, risk_ids,
               estimated_duration, sla_requirement
        FROM ProcessStep
        WHERE step_id = ?
        """,
        (step_id,),
    )
    return rows[0] if rows else None


# ============================================================
# DEPENDENCY QUERIES
# ============================================================


def get_rau_upstream_dependencies(rau_id: str) -> List[Dict[str, Any]]:
    """Fetch RAUs that feed INTO this one."""
    pool = get_pool()
    return pool.execute_query(
        """
        SELECT
            r.rau_id, r.rau_name, r.business_unit, r.criticality,
            d.relationship_type, d.description AS dependency_description
        FROM RAU r
        INNER JOIN RAU_Dependency d ON r.rau_id = d.source_rau_id
        WHERE d.target_rau_id = ?
        ORDER BY r.rau_name
        """,
        (rau_id,),
    )


def get_rau_downstream_dependencies(rau_id: str) -> List[Dict[str, Any]]:
    """Fetch RAUs that this one feeds INTO."""
    pool = get_pool()
    return pool.execute_query(
        """
        SELECT
            r.rau_id, r.rau_name, r.business_unit, r.criticality,
            d.relationship_type, d.description AS dependency_description
        FROM RAU r
        INNER JOIN RAU_Dependency d ON r.rau_id = d.target_rau_id
        WHERE d.source_rau_id = ?
        ORDER BY r.rau_name
        """,
        (rau_id,),
    )


def get_all_dependencies() -> List[Dict[str, Any]]:
    """Get all RAU dependencies (for graph construction)."""
    pool = get_pool()
    return pool.execute_query(
        """
        SELECT source_rau_id, target_rau_id, relationship_type, description
        FROM RAU_Dependency
        ORDER BY source_rau_id, target_rau_id
        """
    )


# ============================================================
# REGULATORY / MCR QUERIES
# ============================================================


def get_rau_mcr_mappings(rau_id: str) -> List[Dict[str, Any]]:
    """Fetch regulatory mappings for an RAU with full traceability."""
    pool = get_pool()
    return pool.execute_query(
        """
        SELECT DISTINCT
            m.mcr_id, m.mcr_name, m.requirement, m.description,
            c.control_id, c.control_name,
            r.regulation_name, r.regulator, r.description AS regulation_description
        FROM MCR m
        INNER JOIN Control_MCR cm ON m.mcr_id = cm.mcr_id
        INNER JOIN Control c ON cm.control_id = c.control_id
        INNER JOIN RAU_Control rc ON c.control_id = rc.control_id
        LEFT JOIN MCR_Regulation mr ON m.mcr_id = mr.mcr_id
        LEFT JOIN Regulation r ON mr.regulation_id = r.regulation_id
        WHERE rc.rau_id = ?
        ORDER BY r.regulation_name, m.mcr_name
        """,
        (rau_id,),
    )


def get_mcr_details(mcr_id: str) -> Optional[Dict[str, Any]]:
    """Get details for a specific MCR."""
    pool = get_pool()
    rows = pool.execute_query(
        """
        SELECT mcr_id, mcr_name, requirement, description
        FROM MCR
        WHERE mcr_id = ?
        """,
        (mcr_id,),
    )
    return rows[0] if rows else None


def get_regulation_details(regulation_name: str) -> Optional[Dict[str, Any]]:
    """Get details for a specific regulation."""
    pool = get_pool()
    rows = pool.execute_query(
        """
        SELECT regulation_id, regulation_name, description, regulator, effective_date
        FROM Regulation
        WHERE regulation_name = ?
        """,
        (regulation_name,),
    )
    return rows[0] if rows else None


def get_all_regulations() -> List[Dict[str, Any]]:
    """Get all regulations."""
    pool = get_pool()
    return pool.execute_query(
        """
        SELECT regulation_id, regulation_name, description, regulator, effective_date
        FROM Regulation
        ORDER BY regulation_name
        """
    )


def get_all_mcrs() -> List[Dict[str, Any]]:
    """Get all MCRs."""
    pool = get_pool()
    return pool.execute_query(
        """
        SELECT mcr_id, mcr_name, requirement, description
        FROM MCR
        ORDER BY mcr_name
        """
    )


def trace_regulation_to_raus(regulation_name: str) -> List[Dict[str, Any]]:
    """
    Full impact analysis: Regulation → MCR → Control → Risk → RAU.
    Finds all RAUs impacted by a regulation.
    """
    pool = get_pool()
    return pool.execute_query(
        """
        SELECT DISTINCT
            reg.regulation_name,
            m.mcr_id, m.mcr_name,
            c.control_id, c.control_name,
            rsk.risk_id, rsk.risk_name, rsk.inherent_rating,
            rau.rau_id, rau.rau_name, rau.criticality, rau.owner
        FROM Regulation reg
        INNER JOIN MCR_Regulation mr ON reg.regulation_id = mr.regulation_id
        INNER JOIN Control_MCR cm ON mr.mcr_id = cm.mcr_id
        INNER JOIN Control c ON cm.control_id = c.control_id
        INNER JOIN Control_Risk cr ON c.control_id = cr.control_id
        INNER JOIN Risk rsk ON cr.risk_id = rsk.risk_id
        INNER JOIN RAU_Risk rr ON rsk.risk_id = rr.risk_id
        INNER JOIN RAU rau ON rr.rau_id = rau.rau_id
        WHERE reg.regulation_name = ?
        ORDER BY rau.criticality DESC, rau.rau_name
        """,
        (regulation_name,),
    )


def trace_rau_to_regulations(rau_id: str) -> List[Dict[str, Any]]:
    """
    Trace from RAU up to Regulations: RAU → Control → MCR → Regulation.
    """
    pool = get_pool()
    return pool.execute_query(
        """
        SELECT DISTINCT
            rau.rau_id, rau.rau_name,
            c.control_id, c.control_name,
            m.mcr_id, m.mcr_name,
            r.regulation_name, r.regulator
        FROM RAU rau
        INNER JOIN RAU_Control rc ON rau.rau_id = rc.rau_id
        INNER JOIN Control c ON rc.control_id = c.control_id
        INNER JOIN Control_MCR cm ON c.control_id = cm.control_id
        INNER JOIN MCR m ON cm.mcr_id = m.mcr_id
        LEFT JOIN MCR_Regulation mr ON m.mcr_id = mr.mcr_id
        LEFT JOIN Regulation r ON mr.regulation_id = r.regulation_id
        WHERE rau.rau_id = ?
        ORDER BY r.regulation_name, m.mcr_name
        """,
        (rau_id,),
    )


# ============================================================
# THIRD PARTY QUERIES
# ============================================================


def get_rau_third_parties(rau_id: str) -> List[Dict[str, Any]]:
    """Fetch third parties involved with this RAU."""
    pool = get_pool()
    return pool.execute_query(
        """
        SELECT tp.third_party_name, tp.service_provided, tp.criticality
        FROM ThirdParty tp
        INNER JOIN RAU_ThirdParty rtp ON tp.third_party_name = rtp.third_party_name
        WHERE rtp.rau_id = ?
        ORDER BY tp.criticality DESC, tp.third_party_name
        """,
        (rau_id,),
    )


def get_all_third_parties() -> List[Dict[str, Any]]:
    """Get all third parties."""
    pool = get_pool()
    return pool.execute_query(
        """
        SELECT third_party_name, service_provided, criticality
        FROM ThirdParty
        ORDER BY criticality DESC, third_party_name
        """
    )


def get_raus_by_third_party(third_party_name: str) -> List[Dict[str, Any]]:
    """Find all RAUs that use a specific third party."""
    pool = get_pool()
    return pool.execute_query(
        """
        SELECT r.rau_id, r.rau_name, r.criticality, r.owner
        FROM RAU r
        INNER JOIN RAU_ThirdParty rtp ON r.rau_id = rtp.rau_id
        WHERE rtp.third_party_name = ?
        ORDER BY r.rau_name
        """,
        (third_party_name,),
    )


# ============================================================
# GAP ANALYSIS QUERIES
# ============================================================


def find_control_gaps(rau_id: str) -> List[Dict[str, Any]]:
    """
    Find risks with no controls mapped in this RAU.
    These are unmitigated risks.
    """
    pool = get_pool()
    return pool.execute_query(
        """
        SELECT r.risk_id, r.risk_name, r.description, r.inherent_rating, r.category
        FROM Risk r
        INNER JOIN RAU_Risk rr ON r.risk_id = rr.risk_id
        WHERE rr.rau_id = ?
          AND r.risk_id NOT IN (
              SELECT cr.risk_id
              FROM Control_Risk cr
              INNER JOIN RAU_Control rc ON cr.control_id = rc.control_id
              WHERE rc.rau_id = ?
          )
        ORDER BY
            CASE r.inherent_rating
                WHEN 'High' THEN 1
                WHEN 'Medium' THEN 2
                WHEN 'Low' THEN 3
            END,
            r.risk_name
        """,
        (rau_id, rau_id),
    )


def find_weakly_controlled_risks(
    rau_id: str, min_controls: int = 1
) -> List[Dict[str, Any]]:
    """
    Find risks that have fewer than min_controls controls mapped.
    """
    pool = get_pool()
    return pool.execute_query(
        """
        SELECT r.risk_id, r.risk_name, r.inherent_rating, r.category,
               COUNT(cr.control_id) AS control_count
        FROM Risk r
        INNER JOIN RAU_Risk rr ON r.risk_id = rr.risk_id
        LEFT JOIN Control_Risk cr ON r.risk_id = cr.risk_id
        LEFT JOIN RAU_Control rc ON cr.control_id = rc.control_id AND rc.rau_id = ?
        WHERE rr.rau_id = ?
        GROUP BY r.risk_id, r.risk_name, r.inherent_rating, r.category
        HAVING COUNT(cr.control_id) <= ?
        ORDER BY r.inherent_rating DESC, control_count ASC
        """,
        (rau_id, rau_id, min_controls),
    )


# ============================================================
# FULL CONTEXT / EVIDENCE PACK
# ============================================================


def get_full_rau_context(rau_id: str) -> Dict[str, Any]:
    """
    Get complete context for an RAU - everything needed for assessments.
    Returns a dictionary with all related data.
    """
    return {
        "rau": get_rau_details(rau_id),
        "risks": get_rau_risks(rau_id),
        "controls": get_rau_controls(rau_id),
        "processes": get_rau_processes(rau_id),
        "process_steps": get_rau_process_steps(rau_id),
        "mcrs": get_rau_mcr_mappings(rau_id),
        "upstream": get_rau_upstream_dependencies(rau_id),
        "downstream": get_rau_downstream_dependencies(rau_id),
        "third_parties": get_rau_third_parties(rau_id),
        "gaps": find_control_gaps(rau_id),
        "regulations": trace_rau_to_regulations(rau_id),
    }


# ============================================================
# SEARCH / DISCOVERY QUERIES
# ============================================================


def search_across_entities(
    keyword: str, limit: int = 10
) -> Dict[str, List[Dict[str, Any]]]:
    """
    Search across multiple entity types for a keyword.
    Useful for general discovery queries.
    """
    pool = get_pool()

    results = {}

    # Search RAUs
    results["raus"] = pool.execute_query(
        """
        SELECT TOP (?) rau_id, rau_name, 'RAU' AS entity_type, criticality
        FROM RAU
        WHERE rau_name LIKE ? OR description LIKE ?
        ORDER BY rau_name
        """,
        (limit, f"%{keyword}%", f"%{keyword}%"),
    )

    # Search Risks
    results["risks"] = pool.execute_query(
        """
        SELECT TOP (?) risk_id, risk_name, 'Risk' AS entity_type, inherent_rating
        FROM Risk
        WHERE risk_name LIKE ? OR description LIKE ?
        ORDER BY risk_name
        """,
        (limit, f"%{keyword}%", f"%{keyword}%"),
    )

    # Search Controls
    results["controls"] = pool.execute_query(
        """
        SELECT TOP (?) control_id, control_name, 'Control' AS entity_type, control_type
        FROM Control
        WHERE control_name LIKE ? OR description LIKE ?
        ORDER BY control_name
        """,
        (limit, f"%{keyword}%", f"%{keyword}%"),
    )

    # Search MCRs
    results["mcrs"] = pool.execute_query(
        """
        SELECT TOP (?) mcr_id, mcr_name, 'MCR' AS entity_type, NULL AS extra
        FROM MCR
        WHERE mcr_name LIKE ? OR requirement LIKE ? OR description LIKE ?
        ORDER BY mcr_name
        """,
        (limit, f"%{keyword}%", f"%{keyword}%", f"%{keyword}%"),
    )

    return results


# ============================================================
# CONVERSATION / MEMORY QUERIES
# ============================================================


def save_conversation(user_id: str, session_id: str) -> int:
    """Create a new conversation and return its ID."""
    pool = get_pool()
    pool.execute_query(
        """
        INSERT INTO Conversation (user_id, session_id)
        OUTPUT INSERTED.conversation_id
        VALUES (?, ?)
        """,
        (user_id, session_id),
    )
    # Need to get the ID back
    result = pool.execute_scalar(
        """
        SELECT TOP 1 conversation_id
        FROM Conversation
        WHERE user_id = ? AND session_id = ?
        ORDER BY started_at DESC
        """,
        (user_id, session_id),
    )
    return result


def save_message(
    conversation_id: int,
    role: str,
    message_text: str,
    intent_classified: str = None,
    entities_extracted: str = None,
    retrieval_sources: str = None,
    llm_model_used: str = None,
    tokens_used: int = None,
    response_time_ms: int = None,
) -> int:
    """Save a conversation message."""
    pool = get_pool()
    pool.execute_query(
        """
        INSERT INTO ConversationMessage (
            conversation_id, role, message_text, intent_classified,
            entities_extracted, retrieval_sources, llm_model_used,
            tokens_used, response_time_ms
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            conversation_id,
            role,
            message_text,
            intent_classified,
            entities_extracted,
            retrieval_sources,
            llm_model_used,
            tokens_used,
            response_time_ms,
        ),
    )
    # Update message count
    pool.execute_query(
        """
        UPDATE Conversation
        SET message_count = message_count + 1
        WHERE conversation_id = ?
        """,
        (conversation_id,),
    )
    return 0  # Simplified


def get_conversation_history(
    conversation_id: int, last_n: int = 10
) -> List[Dict[str, Any]]:
    """Get recent messages from a conversation."""
    pool = get_pool()
    return pool.execute_query(
        """
        SELECT TOP (?) role, message_text, intent_classified, created_at
        FROM ConversationMessage
        WHERE conversation_id = ?
        ORDER BY created_at DESC
        """,
        (last_n, conversation_id),
    )


def get_last_rau_discussed(conversation_id: int) -> Optional[str]:
    """Get the last RAU discussed in a conversation."""
    pool = get_pool()
    return pool.execute_scalar(
        """
        SELECT TOP 1 entities_extracted
        FROM ConversationMessage
        WHERE conversation_id = ? AND entities_extracted IS NOT NULL
        ORDER BY created_at DESC
        """,
        (conversation_id,),
    )


def update_conversation_rau(conversation_id: int, rau_id: str):
    """Update the last RAU discussed in a conversation."""
    pool = get_pool()
    pool.execute_query(
        """
        UPDATE Conversation
        SET last_rau_discussed = ?
        WHERE conversation_id = ?
        """,
        (rau_id, conversation_id),
    )


# ============================================================
# AUDIT LOGGING
# ============================================================


def log_audit(
    user_id: str,
    action_type: str,
    action_detail: str = None,
    session_id: str = None,
    conversation_id: int = None,
    agent_used: str = None,
    intent_classified: str = None,
    data_accessed: str = None,
    llm_calls: int = 0,
    total_tokens: int = 0,
    response_time_ms: int = None,
    success: bool = True,
    error_message: str = None,
    ip_address: str = None,
):
    """Log an audit entry."""
    pool = get_pool()
    pool.execute_query(
        """
        INSERT INTO AuditLog (
            user_id, session_id, conversation_id, action_type, action_detail,
            agent_used, intent_classified, data_accessed, llm_calls,
            total_tokens, response_time_ms, success, error_message, ip_address
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            session_id,
            conversation_id,
            action_type,
            action_detail,
            agent_used,
            intent_classified,
            data_accessed,
            llm_calls,
            total_tokens,
            response_time_ms,
            1 if success else 0,
            error_message,
            ip_address,
        ),
    )


# ============================================================
# EMBEDDING INDEX TRACKING
# ============================================================


def get_embedding_index(
    entity_type: str, entity_id: str, collection: str
) -> Optional[Dict[str, Any]]:
    """Check if an entity has been embedded."""
    pool = get_pool()
    rows = pool.execute_query(
        """
        SELECT id, entity_type, entity_id, chroma_collection, chroma_doc_id,
               source_hash, embedded_at, is_current
        FROM EmbeddingIndex
        WHERE entity_type = ? AND entity_id = ? AND chroma_collection = ? AND is_current = 1
        """,
        (entity_type, entity_id, collection),
    )
    return rows[0] if rows else None


def upsert_embedding_index(
    entity_type: str,
    entity_id: str,
    collection: str,
    chroma_doc_id: str,
    source_hash: str,
):
    """Insert or update an embedding index entry."""
    pool = get_pool()

    # Mark old entries as not current
    pool.execute_query(
        """
        UPDATE EmbeddingIndex
        SET is_current = 0
        WHERE entity_type = ? AND entity_id = ? AND chroma_collection = ?
        """,
        (entity_type, entity_id, collection),
    )

    # Insert new entry
    pool.execute_query(
        """
        INSERT INTO EmbeddingIndex (entity_type, entity_id, chroma_collection, chroma_doc_id, source_hash)
        VALUES (?, ?, ?, ?, ?)
        """,
        (entity_type, entity_id, collection, chroma_doc_id, source_hash),
    )


def get_entities_needing_reindex(
    entity_type: str, collection: str
) -> List[Dict[str, Any]]:
    """Get entities whose source hash has changed and need re-indexing."""
    pool = get_pool()
    return pool.execute_query(
        """
        SELECT ei.entity_id, ei.source_hash AS old_hash
        FROM EmbeddingIndex ei
        WHERE ei.entity_type = ?
          AND ei.chroma_collection = ?
          AND ei.is_current = 1
        """,
        (entity_type, collection),
    )


# ============================================================
# SERVICE QUERIES
# ============================================================


def get_service_details(service_id: str) -> Optional[Dict[str, Any]]:
    """Get service details."""
    pool = get_pool()
    rows = pool.execute_query(
        """
        SELECT service_id, service_name, description
        FROM Service
        WHERE service_id = ?
        """,
        (service_id,),
    )
    return rows[0] if rows else None


def get_process_details(process_id: str) -> Optional[Dict[str, Any]]:
    """Get process details."""
    pool = get_pool()
    rows = pool.execute_query(
        """
        SELECT process_id, process_name, description, service_id
        FROM Process
        WHERE process_id = ?
        """,
        (process_id,),
    )
    return rows[0] if rows else None
