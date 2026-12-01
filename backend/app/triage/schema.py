"""The only LLM output the app accepts (spec 003 FR-006, research R2)."""
from pydantic import BaseModel, ConfigDict, Field

from app.models import TicketCategory, TicketPriority


class TriageResult(BaseModel):
    model_config = ConfigDict(extra="ignore")

    category: TicketCategory
    priority: TicketPriority
    reason: str = Field(min_length=1, max_length=300)
    reply: str | None = Field(default=None, max_length=1500)


def llm_json_schema(*, want_reply: bool) -> dict:
    """Plain JSON schema sent to the model (enums spelled out so it can only pick valid values)."""
    properties = {
        "category": {"type": "string", "enum": [c.value for c in TicketCategory]},
        "priority": {"type": "string", "enum": [p.value for p in TicketPriority]},
        "reason": {"type": "string", "description": "One short sentence."},
    }
    required = ["category", "priority", "reason"]
    if want_reply:
        properties["reply"] = {"type": "string", "description": "2-4 sentence first reply."}
        required.append("reply")
    return {"type": "object", "properties": properties, "required": required}
