from db.connection import get_connection
from models.crm_leads import CrmLead, LeadsCountResponse, LeadsDataResponse


class CrmLeadsService:
    
    @staticmethod
    def get_leads_count_by_status(client_id: str) -> dict:
        """
        Get leads count grouped by status, including total count and data list.
        """
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT status, COUNT(*) as count
                FROM crm_leads
                WHERE client_id = %s
                GROUP BY status
            """, (client_id,))
            count_result = cursor.fetchall()
            data = []
            total_leads_count = 0
            for row in count_result:
                status = row[0] if row[0] is not None else ""
                count = row[1] if row[1] is not None else 0
                data.append({"status": status, "count": count})
                total_leads_count += count
            return LeadsCountResponse(
                total_leads_count=total_leads_count,
                data=data
            )
        finally:
            cursor.close()
            conn.close()
    
    @staticmethod
    def get_leads_count_by_status_single(client_id: str, status: str) -> int:
        """
        Get count of leads for a specific status
        """
        conn = get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT COUNT(*) as count
                FROM crm_leads
                WHERE client_id = %s AND status = %s
            """, (client_id, status))
            result = cursor.fetchone()
            
            return result[0] if result else 0
            
        finally:
            cursor.close()
            conn.close()
          
    @staticmethod
    def get_leads_data_by_status_paginated(client_id: str, status: str, page_no: int, limit: int) -> LeadsDataResponse:
        """
        Get leads data by status with pagination
        """
        conn = get_connection()
        cursor = conn.cursor()
        
        try:
            offset = (page_no - 1) * limit
            
            cursor.execute("""
                SELECT lead_name, phone_number, location, status
                FROM crm_leads
                WHERE client_id = %s AND status = %s
                ORDER BY lead_name
                LIMIT %s OFFSET %s
            """, (client_id, status, limit, offset))
            
            leads_result = cursor.fetchall()
            
            leads = []
            for row in leads_result:
                lead = CrmLead(
                    lead_name=row[0] if row[0] is not None else "",
                    phone=row[1] if len(row) > 1 and row[1] is not None else "",
                    location=row[2] if len(row) > 2 and row[2] is not None else "",
                    status=row[3] if len(row) > 3 and row[3] is not None else ""
                )
                leads.append(lead)
            
            data_response = LeadsDataResponse(
                status=status.lower(),
                count=len(leads),
                leads=leads,
                total_rows=0,  
                page_no=page_no,
                limit=limit,
                total_pages=0  
            )
            data_response.status = status.strip().lower()
            data_response.count = len(data_response.leads)
            
            return data_response
            
        finally:
            cursor.close()
            conn.close()