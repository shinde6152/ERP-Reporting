from db.connection import get_connection
from models.crm_agents_trip import CrmAgentTrip, AgentsSummaryResponse, AgentsCountResponse
from typing import List, Dict, Any


class CrmAgentsTripsService:
    
    @staticmethod
    def get_agents_count_by_status(client_id: str) -> Dict[str, int]:
        conn = get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT status, COUNT(*) as count
                FROM crm_agents_trips
                WHERE client_id = %s
                GROUP BY status
            """, (client_id,))
            count_result = cursor.fetchall()
            
            counts = {row[0]: row[1] for row in count_result}
            return counts
            
        finally:
            cursor.close()
            conn.close()
    
    @staticmethod
    def get_all_agents(client_id: str) -> List[CrmAgentTrip]:
        conn = get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT agent_name, phone, locations AS location, status
                FROM crm_agents_trips
                WHERE client_id = %s
            """, (client_id,))
            agent_result = cursor.fetchall()
            
            agents = []
            for row in agent_result:
                agent = CrmAgentTrip(
                    agent_name=row[0],
                    phone=row[1],
                    location=row[2] if row[2] is not None else "",
                    status=row[3]
                )
                agents.append(agent)
            
            return agents
            
        finally:
            cursor.close()
            conn.close()
    
    @staticmethod
    def get_agents_summary(client_id: str) -> AgentsSummaryResponse:
        """Get summary of agents grouped by status"""
        counts = CrmAgentsTripsService.get_agents_count_by_status(client_id)
        
        all_agents = CrmAgentsTripsService.get_all_agents(client_id)
        
        grouped_agents = {
            "active": [],
            "inactive": []
        }
        
        for agent in all_agents:
            if agent.status == "active":
                grouped_agents["active"].append(agent)
            else:
                grouped_agents["inactive"].append(agent)
        
        response = AgentsSummaryResponse(
            counts={
                "active": counts.get("active", 0),
                "inactive": counts.get("inactive", 0)
            },
            agents=grouped_agents
        )
        
        return response