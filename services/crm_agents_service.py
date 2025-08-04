from db.connection import get_connection
from models.crm_agents import CrmAgent
from typing import List, Dict, Any


class CrmAgentsService:
    
    @staticmethod
    def get_agents_count_by_status(client_id: str) -> Dict[str, int]:
        """
        Get count of agents grouped by status
        """
        conn = get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT status, COUNT(*) as count
                FROM crm_agents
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
    def get_agents_count_by_status_single(client_id: str, status: str) -> int:
        """
        Get count of agents for a specific status
        """
        conn = get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT COUNT(*) as count
                FROM crm_agents
                WHERE client_id = %s AND status = %s
            """, (client_id, status))
            result = cursor.fetchone()
            
            return result[0] if result else 0
            
        finally:
            cursor.close()
            conn.close()
    
    @staticmethod
    def get_agents_by_status_paginated(client_id: str, status: str, page_no: int, limit: int) -> List[CrmAgent]:
        """
        Get agents by specific status with pagination
        """
        conn = get_connection()
        cursor = conn.cursor()
        
        try:
            offset = (page_no - 1) * limit
            
            cursor.execute("""
                SELECT agent_name, phone, locations, status
                FROM crm_agents
                WHERE client_id = %s AND status = %s
                ORDER BY agent_name
                LIMIT %s OFFSET %s
            """, (client_id, status, limit, offset))
            agent_result = cursor.fetchall()
            
            agents = []
            for row in agent_result:
                agent = CrmAgent(
                    agent_name=row[0],
                    phone=row[1] if row[1] is not None else "",
                    location=row[2] if row[2] is not None else "",
                    status=row[3]
                )
                agents.append(agent)
            
            return agents
            
        finally:
            cursor.close()
            conn.close()
    