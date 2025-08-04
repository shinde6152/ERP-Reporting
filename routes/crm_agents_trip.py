from fastapi import APIRouter, HTTPException, Query
from services.crm_agents_trips_services import CrmAgentsTripsService
from models.crm_agents_trip import AgentsSummaryResponse
from config.logging_config import logger
logger=logger(__name__)

router = APIRouter(prefix="/crm-agents", tags=["CRM Agents trip"])


@router.get("/summary", response_model=AgentsSummaryResponse)
def get_agents_summary(client_id: str = Query(..., description="Client ID is required")):
    if not client_id or client_id.strip() == "":
        logger.warning("client_id is missing or empty in get_agents_summary")
        raise HTTPException(status_code=400, detail="client_id is required and cannot be empty")
    
    try:
        logger.info("Fetching agents summary for client_id: %s", client_id.strip())
        summary = CrmAgentsTripsService.get_agents_summary(client_id.strip())
        return summary
    except Exception as e:
        logger.error("Error fetching agents summary for client_id %s: %s", client_id, e, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error fetching agents summary: {str(e)}")