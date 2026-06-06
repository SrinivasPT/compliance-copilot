# skills/generation.py


def get_evidence_pack(rau_id: str, context: "AgentContext") -> "AgentContext":
    """Fetches everything known about an RAU for assessment purposes."""
    from skills.retrieval import (
        get_rau_details,
        get_rau_risks,
        get_rau_controls,
        get_rau_process_steps,
    )

    context.rau_details = get_rau_details(rau_id)
    context.risks = get_rau_risks(rau_id)
    context.controls = get_rau_controls(rau_id)
    context.process_steps = get_rau_process_steps(rau_id)

    return context
