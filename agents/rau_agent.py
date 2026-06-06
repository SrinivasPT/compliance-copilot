# agents/rau_agent.py

from .base_agent import BaseAgent, AgentContext
from skills.retrieval import (
    get_rau_details,
    get_rau_risks,
    get_rau_controls,
    get_rau_process_steps,
    get_rau_process_step,
    get_controls_for_risk,
    get_rau_upstream_dependencies,
    get_rau_downstream_dependencies,
    get_rau_mcr_mappings,
    get_rau_third_parties,
)
from skills.retrieval_pipeline import create_retrieval_pipeline
from skills.structured_embedder import get_structured_store
from config import RetrievalConfig
from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, List
import json
import logging

logger = logging.getLogger(__name__)


# ============================================================
# Intent Classification Types
# ============================================================


class RetrievalIntent(str, Enum):
    """What does the user actually want to know?"""

    OVERVIEW = "overview"
    RISKS = "risks"
    CONTROLS = "controls"
    CONTROLS_FOR_SPECIFIC_RISK = "controls_for_specific_risk"
    PROCESS_FLOW = "process_flow"
    PROCESS_STEP = "process_step"
    UPSTREAM_DEPENDENCIES = "upstream_dependencies"
    DOWNSTREAM_DEPENDENCIES = "downstream_dependencies"
    ALL_DEPENDENCIES = "all_dependencies"
    REGULATORY = "regulatory"
    THIRD_PARTIES = "third_parties"
    CONTROL_GAP = "control_gap"
    CONTROL_EFFECTIVENESS = "control_effectiveness"
    RISK_ASSESSMENT_HELP = "risk_assessment_help"
    COMPLIANCE_QUESTION = "compliance_question"
    COMPARISON = "comparison"  # Compare two RAUs, two controls, etc.


@dataclass
class ClassifiedQuery:
    """Structured output from LLM intent classification."""

    rau_id: Optional[str] = None
    primary_intent: Optional[RetrievalIntent] = None
    secondary_intents: List[RetrievalIntent] = field(default_factory=list)

    # Extracted entities
    risk_id: Optional[str] = None
    control_id: Optional[str] = None
    step_number: Optional[int] = None
    mcr_id: Optional[str] = None
    regulation_name: Optional[str] = None
    third_party_name: Optional[str] = None

    # For comparison queries
    second_rau_id: Optional[str] = None

    # Raw classification for debugging
    classification_confidence: float = 0.0
    classification_reasoning: str = ""

    def has_intent(self, intent: RetrievalIntent) -> bool:
        return intent == self.primary_intent or intent in self.secondary_intents


# ============================================================
# LLM Intent Classification Prompt
# ============================================================

INTENT_CLASSIFICATION_PROMPT = """You are a classifier for a bank's compliance knowledge system.
Your job is to analyze user queries about Risk Assessment Units (RAUs) and determine:
1. What the user is asking about (intent)
2. Any specific entities mentioned (RAU IDs, risk IDs, control IDs, etc.)

## Available Intents

- **overview**: General question about what an RAU does, its purpose
- **risks**: Questions about risks associated with an RAU
- **controls**: Questions about controls in an RAU
- **controls_for_specific_risk**: What controls mitigate a specific risk
- **process_flow**: Walk through the process, explain the flow
- **process_step**: Questions about a specific step in the process
- **upstream_dependencies**: What feeds into this RAU, inputs
- **downstream_dependencies**: What this RAU feeds into, outputs, handoffs
- **all_dependencies**: Both upstream and downstream
- **regulatory**: Regulations, MCRs, compliance requirements applicable
- **third_parties**: Vendors, third parties, external services involved
- **control_gap**: Missing controls, unmitigated risks, gaps
- **control_effectiveness**: How well a control works, control ratings
- **risk_assessment_help**: Help with risk assessment, rating, questionnaire
- **compliance_question**: Regulatory compliance, rule interpretation
- **comparison**: Comparing two things (two RAUs, two controls, etc.)

## Entity Types to Extract
- rau_id: RAU identifier (e.g., RAU-001, RAU-123)
- risk_id: Risk identifier (e.g., RISK-101)
- control_id: Control identifier (e.g., CTRL-201)
- step_number: Process step number (e.g., step 4)
- mcr_id: MCR identifier (e.g., MCR-456)
- regulation_name: Regulation name (e.g., "SOX", "Reg W", "Basel III")
- third_party_name: Third party name (e.g., "SWIFT", "Fiserv")
- second_rau_id: Second RAU for comparisons

## Rules
1. primary_intent must be exactly one of the available intents
2. secondary_intents can have 0-3 additional intents if the query is multi-faceted
3. Extract entities ONLY if explicitly mentioned in the query
4. Use null for missing entities, not empty strings
5. If no RAU is mentioned, rau_id can be null
6. Default to "overview" if the intent is genuinely unclear

## Example 1
User: "What risks does RAU-001 face?"
Response: {{"rau_id": "RAU-001", "primary_intent": "risks", "secondary_intents": [],
"risk_id": null, "control_id": null, "step_number": null, "mcr_id": null,
"regulation_name": null, "third_party_name": null, "second_rau_id": null}}

## Example 2
User: "How does CTRL-201 mitigate RISK-101 in RAU-005?"
Response: {{"rau_id": "RAU-005", "primary_intent": "controls_for_specific_risk",
"secondary_intents": ["control_effectiveness"], "risk_id": "RISK-101", "control_id": "CTRL-201",
"step_number": null, "mcr_id": null, "regulation_name": null, "third_party_name": null,
"second_rau_id": null}}

## Example 3
User: "Walk me through step 4 of the wire transfer process in RAU-001 and explain what controls apply"
Response: {{"rau_id": "RAU-001", "primary_intent": "process_step",
"secondary_intents": ["controls"], "risk_id": null, "control_id": null, "step_number": 4,
"mcr_id": null, "regulation_name": null, "third_party_name": null, "second_rau_id": null}}

## Example 4
User: "What are the SOX compliance requirements for our payment processing?"
Response: {{"rau_id": null, "primary_intent": "compliance_question",
"secondary_intents": ["regulatory"], "risk_id": null, "control_id": null, "step_number": null,
"mcr_id": null, "regulation_name": "SOX", "third_party_name": null, "second_rau_id": null}}

## Example 5
User: "Compare the controls in RAU-001 and RAU-002"
Response: {{"rau_id": "RAU-001", "primary_intent": "comparison", "secondary_intents": ["controls"],
"risk_id": null, "control_id": null, "step_number": null, "mcr_id": null,
"regulation_name": null, "third_party_name": null, "second_rau_id": "RAU-002"}}

## Now classify this query
User: {query}

Respond with ONLY valid JSON. No explanation, no markdown, just the JSON object."""


# ============================================================
# The Updated RAU Agent
# ============================================================


class RAUAgent(BaseAgent):
    """Answers questions about RAUs with LLM-based intent classification."""

    def __init__(self, llm_client):
        system_prompt = """You are a knowledgeable operations analyst at a large US bank.
You help colleagues understand their Risk Assessment Units (RAUs).

Your role is to:
- Explain what a specific RAU does
- Describe the process flow and key steps
- List the associated risks and controls
- Explain how controls mitigate specific risks
- Identify upstream and downstream dependencies

Always:
- Be precise and factual
- Cite specific control IDs and risk IDs
- Mention third parties when relevant
- Keep explanations business-friendly but accurate
- When comparing, use structured comparisons
- When the user hasn't specified an RAU but is asking about regulatory requirements,
  explain what you would need to know to identify the relevant RAUs"""

        super().__init__("RAU Agent", system_prompt, llm_client)

        # Initialize retrieval components (lazy initialization)
        self.config = RetrievalConfig()
        self._retrieval_pipeline = None
        self._structured_store = None

    @property
    def retrieval_pipeline(self):
        """Lazy initialization of retrieval pipeline."""
        if self._retrieval_pipeline is None:
            logger.info("Initializing retrieval pipeline...")
            self._retrieval_pipeline = create_retrieval_pipeline(self.llm, self.config)
        return self._retrieval_pipeline

    @property
    def structured_store(self):
        """Lazy initialization of structured store."""
        if self._structured_store is None:
            logger.info("Initializing structured store...")
            self._structured_store = get_structured_store(self.config)
        return self._structured_store

    # ============================================================
    # PLAN PHASE: LLM-based intent classification
    # ============================================================

    def plan(self, query: str) -> AgentContext:
        """Use LLM to classify intent and extract entities."""
        context = AgentContext()

        # Classify the query using LLM
        classified = self._classify_with_llm(query)

        if not classified:
            print("  Classification failed, defaulting to overview")
            context.metadata = {
                "classification_failed": True,
                "classified_query": ClassifiedQuery(
                    primary_intent=RetrievalIntent.OVERVIEW
                ),
            }
            return context

        # Log the classification
        if classified.primary_intent:
            print(
                "  Intent: {} (confidence: {:.2f})".format(
                    classified.primary_intent.value,
                    classified.classification_confidence,
                )
            )
        if classified.secondary_intents:
            secondary_values = [i.value for i in classified.secondary_intents]
            print(f"  Secondary: {secondary_values}")
        if classified.rau_id:
            print(f"  RAU: {classified.rau_id}")
        if classified.risk_id:
            print(f"  Risk: {classified.risk_id}")
        if classified.control_id:
            print(f"  Control: {classified.control_id}")
        if classified.step_number:
            print(f"  Step: {classified.step_number}")

        # Store the classified query for the retrieve phase
        context.metadata = {
            "classified_query": classified,
            "classification_reasoning": classified.classification_reasoning,
        }

        return context

    def _classify_with_llm(self, query: str) -> Optional[ClassifiedQuery]:
        """
        Send query to LLM for classification.
        Uses a fast/cheap model for this (not the main reasoning model).
        """
        prompt = INTENT_CLASSIFICATION_PROMPT.format(query=query)

        response_text = ""
        try:
            # Use a fast model for classification (e.g., GPT-3.5 or Haiku)
            # This is much cheaper than using GPT-4 for every query
            response = self.llm.complete(
                prompt,
                model="deepseek-chat",  # Use DeepSeek model
                temperature=0.0,  # Deterministic
                max_tokens=300,
            )

            # Parse the JSON response
            # Handle potential markdown wrapping
            response_text = response.strip()
            if response_text.startswith("```"):
                response_text = response_text.split("```")[1]
                if response_text.startswith("json"):
                    response_text = response_text[4:]

            data = json.loads(response_text)

            # Map string to enum
            primary_intent = RetrievalIntent(data.get("primary_intent", "overview"))
            secondary_intents = [
                RetrievalIntent(i)
                for i in data.get("secondary_intents", [])
                if i in RetrievalIntent.__members__
            ]

            return ClassifiedQuery(
                rau_id=data.get("rau_id"),
                primary_intent=primary_intent,
                secondary_intents=secondary_intents,
                risk_id=data.get("risk_id"),
                control_id=data.get("control_id"),
                step_number=data.get("step_number"),
                mcr_id=data.get("mcr_id"),
                regulation_name=data.get("regulation_name"),
                third_party_name=data.get("third_party_name"),
                second_rau_id=data.get("second_rau_id"),
                classification_confidence=0.95,  # Could extract from model logprobs
                classification_reasoning="",
            )

        except json.JSONDecodeError as e:
            print(f"  ⚠️ Failed to parse LLM classification: {e}")
            print(f"  Raw response: {response_text[:200]}")
            return None

        except Exception as e:
            print(f"  ⚠️ Classification error: {e}")
            return None

    # ============================================================
    # RETRIEVE PHASE: Execute based on classified intent
    # ============================================================

    def retrieve(self, query: str, context: AgentContext) -> AgentContext:
        """Execute targeted retrieval based on LLM classification."""

        classified: Optional[ClassifiedQuery] = (
            context.metadata.get("classified_query") if context.metadata else None
        )

        if not classified or not isinstance(classified, ClassifiedQuery):
            return context

        # If no RAU specified and query isn't about a specific RAU,
        # we can't do RAU-specific retrieval
        if not classified.rau_id and classified.primary_intent not in [
            RetrievalIntent.COMPLIANCE_QUESTION,
            RetrievalIntent.REGULATORY,
        ]:
            print("  No RAU specified, skipping RAU-specific retrieval")
            return context

        rau_id = classified.rau_id

        # --- Always fetch basic RAU details if RAU is specified ---
        if rau_id:
            print(f"  Fetching basic details for {rau_id}...")
            context.rau_details = get_rau_details(rau_id)

        # --- Fetch based on primary intent ---
        # Only proceed with RAU-specific retrieval if rau_id is available

        if rau_id and classified.has_intent(RetrievalIntent.OVERVIEW):
            self._retrieve_overview(rau_id, context)

        if rau_id and classified.has_intent(RetrievalIntent.RISKS):
            self._retrieve_risks(rau_id, context)

        if rau_id and classified.has_intent(RetrievalIntent.CONTROLS):
            self._retrieve_controls(rau_id, context)

        if (
            rau_id
            and classified.has_intent(RetrievalIntent.CONTROLS_FOR_SPECIFIC_RISK)
            and classified.risk_id
        ):
            self._retrieve_controls_for_risk(rau_id, classified.risk_id, context)

        if rau_id and classified.has_intent(RetrievalIntent.PROCESS_FLOW):
            self._retrieve_process(rau_id, context)

        if (
            rau_id
            and classified.has_intent(RetrievalIntent.PROCESS_STEP)
            and classified.step_number is not None
        ):
            self._retrieve_process_step(rau_id, classified.step_number, context)

        if rau_id and classified.has_intent(RetrievalIntent.UPSTREAM_DEPENDENCIES):
            self._retrieve_upstream(rau_id, context)

        if rau_id and classified.has_intent(RetrievalIntent.DOWNSTREAM_DEPENDENCIES):
            self._retrieve_downstream(rau_id, context)

        if rau_id and classified.has_intent(RetrievalIntent.ALL_DEPENDENCIES):
            self._retrieve_upstream(rau_id, context)
            self._retrieve_downstream(rau_id, context)

        if classified.has_intent(RetrievalIntent.REGULATORY):
            self._retrieve_regulatory(rau_id, context)

        if rau_id and classified.has_intent(RetrievalIntent.THIRD_PARTIES):
            self._retrieve_third_parties(rau_id, context)

        if rau_id and classified.has_intent(RetrievalIntent.CONTROL_GAP):
            self._retrieve_for_gap_analysis(rau_id, context)

        if rau_id and classified.has_intent(RetrievalIntent.CONTROL_EFFECTIVENESS):
            self._retrieve_controls(rau_id, context)
            # Also fetch risks to assess what controls are supposed to mitigate
            self._retrieve_risks(rau_id, context)

        if rau_id and classified.has_intent(RetrievalIntent.COMPARISON):
            self._retrieve_controls(rau_id, context)
            if classified.second_rau_id:
                # For comparison, we need both RAUs
                context.metadata["second_rau_id"] = classified.second_rau_id
                # We'll handle the second RAU retrieval in a separate flow
                # This is a more complex case we'll build out later

        # --- Also fetch for secondary intents if they add useful context ---
        # Only if they don't duplicate what we already fetched
        if rau_id:
            for secondary in classified.secondary_intents:
                if secondary == RetrievalIntent.CONTROLS and not context.controls:
                    self._retrieve_controls(rau_id, context)
                if secondary == RetrievalIntent.RISKS and not context.risks:
                    self._retrieve_risks(rau_id, context)

        # --- NEW: Supplement with semantic search for narrative/process content ---
        if rau_id and classified.primary_intent in [
            RetrievalIntent.PROCESS_FLOW,
            RetrievalIntent.PROCESS_STEP,
            RetrievalIntent.OVERVIEW,
        ]:
            self._supplement_with_semantic_search(query, rau_id, context)

        # --- NEW: Use semantic search to find relevant RAUs when none specified ---
        if not rau_id and classified.primary_intent in [
            RetrievalIntent.COMPLIANCE_QUESTION,
            RetrievalIntent.REGULATORY,
        ]:
            self._find_relevant_raus(query, context)

        # Log summary
        self._log_retrieval_summary(context)

        return context

    # ============================================================
    # Individual retrieval methods (each does ONE thing)
    # ============================================================

    def _retrieve_overview(self, rau_id: str, context: AgentContext):
        """For overview, get a curated set of key information."""
        print("  Fetching overview package...")
        context.risks = get_rau_risks(rau_id)
        context.controls = get_rau_controls(rau_id)
        context.process_steps = get_rau_process_steps(rau_id)
        context.metadata["is_overview"] = True

    def _retrieve_risks(self, rau_id: str, context: AgentContext):
        print("  Fetching risks...")
        context.risks = get_rau_risks(rau_id)

    def _retrieve_controls(self, rau_id: str, context: AgentContext):
        print("  Fetching controls...")
        context.controls = get_rau_controls(rau_id)

    def _retrieve_controls_for_risk(
        self, rau_id: str, risk_id: str, context: AgentContext
    ):
        print(f"  Fetching controls for {risk_id}...")
        context.controls = get_controls_for_risk(rau_id, risk_id)

    def _retrieve_process(self, rau_id: str, context: AgentContext):
        print("  Fetching process steps...")
        context.process_steps = get_rau_process_steps(rau_id)

    def _retrieve_process_step(
        self, rau_id: str, step_number: int, context: AgentContext
    ):
        print(f"  Fetching process step {step_number}...")
        context.process_steps = get_rau_process_step(rau_id, step_number)

    def _retrieve_upstream(self, rau_id: str, context: AgentContext):
        print("  Fetching upstream dependencies...")
        context.input_raus = get_rau_upstream_dependencies(rau_id)

    def _retrieve_downstream(self, rau_id: str, context: AgentContext):
        print("  Fetching downstream dependencies...")
        context.handoff_raus = get_rau_downstream_dependencies(rau_id)

    def _retrieve_regulatory(self, rau_id: Optional[str], context: AgentContext):
        print("  Fetching MCR mappings...")
        if rau_id:
            context.mcr_mappings = get_rau_mcr_mappings(rau_id)
        # If no RAU specified, this might be a general regulatory question
        # We'll handle that in the execute phase with a different prompt

    def _retrieve_third_parties(self, rau_id: str, context: AgentContext):
        print("  Fetching third parties...")
        context.third_parties = get_rau_third_parties(rau_id)

    def _retrieve_for_gap_analysis(self, rau_id: str, context: AgentContext):
        """For gap analysis, we need both risks and controls to find unmitigated risks."""
        print("  Fetching risks and controls for gap analysis...")
        context.risks = get_rau_risks(rau_id)
        context.controls = get_rau_controls(rau_id)
        context.metadata["gap_analysis"] = True

    def _log_retrieval_summary(self, context: AgentContext):
        """Log what was fetched."""
        parts = []
        if context.risks:
            parts.append(f"{len(context.risks)} risks")
        if context.controls:
            parts.append(f"{len(context.controls)} controls")
        if context.process_steps:
            parts.append(f"{len(context.process_steps)} process steps")
        if context.input_raus:
            parts.append(f"{len(context.input_raus)} upstream")
        if context.handoff_raus:
            parts.append(f"{len(context.handoff_raus)} downstream")
        if context.mcr_mappings:
            parts.append(f"{len(context.mcr_mappings)} MCRs")
        if context.third_parties:
            parts.append(f"{len(context.third_parties)} third parties")

        print(f"  Retrieved: {', '.join(parts) if parts else 'basic details only'}")

    # ============================================================
    # EXECUTE PHASE: Context-aware prompt construction
    # ============================================================

    def execute(self, query: str, context: AgentContext) -> str:
        """Generate response with intent-aware prompting."""

        classified: Optional[ClassifiedQuery] = (
            context.metadata.get("classified_query") if context.metadata else None
        )

        # Build the prompt based on intent
        intent_guidance = self._get_intent_guidance(classified)

        prompt = f"""You are a knowledgeable operations analyst at a large US bank.
You help colleagues understand their Risk Assessment Units (RAUs).

## User Query
{query}

## Response Guidance
{intent_guidance}

## Available Data
{
            context.to_text()
            if not context.is_empty()
            else (
                "No specific RAU data was found. Respond based on your general banking knowledge, "
                "but clearly state what you're assuming."
            )
        }

## Instructions
- Answer the user's query using the data provided above
- {intent_guidance}
- Cite specific IDs when referencing risks, controls, or MCRs
- If data is missing, say what you'd need to know
- Keep the response focused on what was asked

## Response:"""

        response = self.llm.complete(prompt)
        return response

    def _get_intent_guidance(self, classified: Optional[ClassifiedQuery]) -> str:
        """Get specific guidance based on the classified intent."""

        if not classified or not classified.primary_intent:
            return "Provide a general overview of the RAU if mentioned."

        guidance_map = {
            RetrievalIntent.OVERVIEW: (
                "Provide a structured overview covering: purpose, key risks, "
                "main controls, and dependencies. Keep it concise."
            ),
            RetrievalIntent.RISKS: (
                "List and explain the risks. For each risk, mention the inherent "
                "rating and what could go wrong. If controls exist for these risks, "
                "mention the control IDs."
            ),
            RetrievalIntent.CONTROLS: (
                "Detail each control: its type (preventive/detective), whether it's "
                "automated, and what risks it mitigates. Mention control IDs."
            ),
            RetrievalIntent.CONTROLS_FOR_SPECIFIC_RISK: (
                "Focus on the specific risk mentioned. Explain which controls mitigate "
                "it, how they work, and whether there are any residual risks."
            ),
            RetrievalIntent.PROCESS_FLOW: (
                "Walk through the process step by step. For each step, mention: "
                "what happens, which system is used, inputs from other RAUs, and "
                "handoffs to other RAUs or third parties."
            ),
            RetrievalIntent.PROCESS_STEP: (
                "Detail the specific process step. Explain what happens, which systems "
                "are involved, what triggers this step, and what happens next."
            ),
            RetrievalIntent.UPSTREAM_DEPENDENCIES: (
                "Focus on what feeds into this RAU. List upstream RAUs, what data or "
                "outputs they provide, and any SLAs or timing dependencies."
            ),
            RetrievalIntent.DOWNSTREAM_DEPENDENCIES: (
                "Focus on what this RAU feeds into. List downstream RAUs and third parties, "
                "what they receive, and the impact if this RAU fails."
            ),
            RetrievalIntent.ALL_DEPENDENCIES: (
                "Map the full dependency chain: what feeds in, what flows out. "
                "Identify critical paths and single points of failure."
            ),
            RetrievalIntent.REGULATORY: (
                "List applicable MCRs and regulations. For each, explain the requirement "
                "in business terms and which controls address it."
            ),
            RetrievalIntent.THIRD_PARTIES: (
                "Detail each third party: what service they provide, which process steps "
                "they're involved in, and any regulatory considerations."
            ),
            RetrievalIntent.CONTROL_GAP: (
                "Analyze risks vs controls. Identify any risks that lack sufficient "
                "controls. Highlight unmitigated or under-mitigated risks."
            ),
            RetrievalIntent.CONTROL_EFFECTIVENESS: (
                "Assess control effectiveness based on available data: control type, "
                "automation, frequency, and the risks it mitigates. Note that final "
                "effectiveness ratings require testing results."
            ),
            RetrievalIntent.COMPLIANCE_QUESTION: (
                "Explain the regulatory requirement in business language. If a specific "
                "RAU is mentioned, show how it complies. If not, explain how to identify "
                "which RAUs would be impacted."
            ),
            RetrievalIntent.COMPARISON: (
                "Structure the comparison clearly. Use a side-by-side format if helpful. "
                "Highlight key differences and similarities."
            ),
            RetrievalIntent.RISK_ASSESSMENT_HELP: (
                "Provide information relevant to risk assessment. Mention inherent risk "
                "ratings, control environment, and factors that would affect residual risk."
            ),
        }

        return guidance_map.get(
            classified.primary_intent,
            "Answer the user's question based on the available data.",
        )

    # ============================================================
    # NEW: Semantic search supplementation methods
    # ============================================================

    def _supplement_with_semantic_search(
        self, query: str, rau_id: str, context: AgentContext
    ):
        """
        Enrich SQL results with semantically similar entities and process narrative.
        Uses the retrieval pipeline for semantic search.
        """
        try:
            logger.info(f"Supplementing with semantic search for {rau_id}")

            # Use retrieval pipeline to get semantic results
            semantic_results = self.retrieval_pipeline.retrieve_process_steps(
                query, rau_id, top_k=5
            )

            if semantic_results:
                context.semantic_context = semantic_results
                logger.info(f"Added {len(semantic_results)} semantic search results")

        except Exception as e:
            logger.error(f"Semantic search supplementation failed: {e}")
            # Don't fail the whole retrieval if semantic search fails

    def _find_relevant_raus(self, query: str, context: AgentContext):
        """
        When no RAU is specified, use semantic search to find relevant RAUs.
        """
        try:
            logger.info("Searching for relevant RAUs...")

            # Search for similar RAUs
            similar_raus = self.structured_store.search_similar_raus(query, top_k=5)

            if similar_raus:
                if not context.similar_entities:
                    context.similar_entities = {}
                context.similar_entities["raus"] = similar_raus
                logger.info(f"Found {len(similar_raus)} potentially relevant RAUs")

        except Exception as e:
            logger.error(f"RAU search failed: {e}")
            # Don't fail the whole retrieval
