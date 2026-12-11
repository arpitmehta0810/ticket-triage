from typing import Literal
from pydantic import BaseModel, Field

Category = Literal["Billing", "Refund", "Shipping", "Account", "Bug report", "Fraud", "Product inquiry", "Other"]
Priority = Literal["P1", "P2", "P3", "P4"]
Sentiment = Literal["Angry", "Frustrated", "Neutral", "Positive"]

# Team is derived from category in code, not left to the LLM: one less thing the model can get wrong.
ROUTING = {
    "Billing": "Payments team",
    "Refund": "Payments team",
    "Shipping": "Logistics team",
    "Account": "Customer Support",
    "Bug report": "Engineering",
    "Fraud": "Trust & Safety",
    "Product inquiry": "Sales",
    "Other": "Customer Support",
}

# SLA = hours allowed before first response
SLA_HOURS = {"P1": 1, "P2": 4, "P3": 24, "P4": 72}


class LLMTriage(BaseModel):
    """Exactly what the LLM must return. Anything else fails validation and triggers a retry."""
    category: Category
    priority: Priority
    sentiment: Sentiment
    confidence: float = Field(ge=0, le=1)
    reply: str = Field(min_length=10, max_length=800)
