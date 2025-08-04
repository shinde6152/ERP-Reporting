from fastapi import APIRouter, HTTPException, Query
from services.crm_agents_service import CrmAgentsService
from models.crm_agents import AgentsStatusCountResponse, AgentsByStatusResponse
import math
from config.logging_config import logger
logger=logger(__name__)

router = APIRouter(prefix="/crm-agents", tags=["CRM Agents"])

@router.get("/status-count", response_model=AgentsStatusCountResponse)
def get_agents_status_count(client_id: str = Query(..., description="Client ID is required")):
    if not client_id or client_id.strip() == "":
        logger.warning("client_id is missing or empty in get_agents_status_count")
        raise HTTPException(status_code=400, detail="client_id is required and cannot be empty")
    
    try:
        logger.info("Fetching agents status count for client_id: %s", client_id.strip())
        counts = CrmAgentsService.get_agents_count_by_status(client_id.strip())
        return AgentsStatusCountResponse(counts=counts)
    except Exception as e:
        logger.error("Error fetching agents status count for client_id %s: %s", client_id, e, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error fetching agents status count: {str(e)}")


@router.get("/data", response_model=AgentsByStatusResponse)
def get_agents_by_status(
    client_id: str = Query(..., description="Client ID is required"),
    status: str = Query(..., description="Status filter: 'A' for active, 'I' for inactive"),
    page_no: int = Query(1, ge=1, description="Page number (starts from 1)"),
    limit: int = Query(20, ge=1, description="Number of records per page")
):
    if not client_id or client_id.strip() == "":
        logger.warning("client_id is missing or empty in get_agents_by_status")
        raise HTTPException(status_code=400, detail="client_id is required and cannot be empty")
    
    if not status or status.strip() == "":
        logger.warning("status is missing or empty in get_agents_by_status")
        raise HTTPException(status_code=400, detail="status is required and cannot be empty")
    
    # Validate status
    valid_statuses = ["A", "I"]
    if status.upper() not in valid_statuses:
        logger.warning("Invalid status '%s' provided in get_agents_by_status", status)
        raise HTTPException(
            status_code=400, 
            detail="Invalid status. Use 'A' for active or 'I' for inactive."
        )
    
    try:
        logger.info("Fetching agents for client_id: %s, status: %s, page_no: %d, limit: %d", client_id.strip(), status.upper(), page_no, limit)
        # Get total count first
        total_count = CrmAgentsService.get_agents_count_by_status_single(client_id.strip(), status.upper())
        
        # Calculate total pages
        total_pages = math.ceil(total_count / limit) if total_count > 0 else 1
        
        # Validate page number
        if page_no > total_pages:
            logger.warning("Requested page_no %d exceeds total_pages %d for client_id %s and status %s", page_no, total_pages, client_id, status)
            raise HTTPException(
                status_code=400,
                detail=f"Page number {page_no} exceeds total pages {total_pages}"
            )
        
        # Get paginated agents
        agents = CrmAgentsService.get_agents_by_status_paginated(
            client_id.strip(), 
            status.upper(), 
            page_no, 
            limit
        )
        
        return AgentsByStatusResponse(
            status=status.upper(),
            count=len(agents),
            agents=agents,
            total_rows=total_count,
            page_no=page_no,
            limit=limit,
            total_pages=total_pages
        )
    except Exception as e:
        logger.error("Error fetching agents by status for client_id %s, status %s: %s", client_id, status, e, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error fetching agents by status: {str(e)}")