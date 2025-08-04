from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


class CrmAgentTrip(BaseModel):
    agent_name: str
    phone: str
    location: str
    status: str


class AgentsSummaryResponse(BaseModel):
    counts: Dict[str, int]
    agents: Dict[str, List[CrmAgentTrip]]


class AgentsCountResponse(BaseModel):
    active: int
    inactive: int