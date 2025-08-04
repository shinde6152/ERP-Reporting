from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


class CrmAgent(BaseModel):
    agent_name: str
    phone: str
    location: Optional[str] = None
    status: str


class AgentsCountResponse(BaseModel):
    active: int
    inactive: int


class AgentsByStatusResponse(BaseModel):
    status: str
    count: int
    agents: List[CrmAgent]
    total_rows: int
    page_no: int
    limit: int
    total_pages: int


class AgentsStatusCountResponse(BaseModel):
    counts: Dict[str, int]