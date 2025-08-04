from typing import Optional, List, Dict, Any, Tuple
from datetime import date
from db.connection import get_connection
from models.admission_report import (
    KPISummaryResponse, 
    AdmissionTrendResponse, 
    AdmissionTrendItem,
    AdmissionFunnelResponse,
    AdmissionFunnelItem,
    AdmissionTypeResponse,
    AdmissionTypeItem,
    CategoryDistributionItem,
    CategoryDistributionResponse,
)


class AdmissionReportService:
    """Service class for handling admission report related operations"""

    @staticmethod
    def _build_base_filters(
        client_id: str,
        academic_session_id: Optional[str] = None,
        course_id: Optional[str] = None,
        class_id: Optional[str] = None,
        division_id: Optional[str] = None,
        user_id: Optional[str] = None,
        admission_id: Optional[str] = None
    ) -> Tuple[List[str], List[Any]]:
        """Build common WHERE clause filters and parameters"""
        filters = ["client_id = %s"]
        params = [client_id]

        if academic_session_id:
            filters.append("academic_session_id = %s")
            params.append(academic_session_id)
        if class_id:
            filters.append("class_id = %s")
            params.append(class_id)
        if course_id:
            filters.append("course_id = %s")
            params.append(course_id)
        if division_id:
            filters.append("division_id = %s")
            params.append(division_id)
        if user_id:
            filters.append("user_id = %s")
            params.append(user_id)
        if admission_id:
            filters.append("admission_id = %s")
            params.append(admission_id)

        return filters, params

    @staticmethod
    def get_kpi_summary(
        client_id: str,
        academic_session_id: Optional[str] = None,
        course_id: Optional[str] = None,
        class_id: Optional[str] = None,
        division_id: Optional[str] = None,
        user_id: Optional[str] = None,
        admission_id: Optional[str] = None
    ) -> KPISummaryResponse:
        """Get KPI summary for admissions with counts and percentages for each gender"""
        
        filters, params = AdmissionReportService._build_base_filters(
            client_id=client_id,
            academic_session_id=academic_session_id,
            course_id=course_id,
            class_id=class_id,
            division_id=division_id,
            user_id=user_id,
            admission_id=admission_id
        )
        
        where_sql = "WHERE " + " AND ".join(filters) if filters else ""
        
        conn = get_connection()
        cur = conn.cursor()
        
        try:
            # Get total admissions
            cur.execute(f"SELECT COUNT(*) FROM addmission_report {where_sql}", tuple(params))
            total_admissions = cur.fetchone()[0]
            
            # Get gender breakdown
            cur.execute(f"""
            SELECT LOWER(COALESCE(gender, 'other')), COUNT(*) 
            FROM addmission_report {where_sql}
            GROUP BY LOWER(COALESCE(gender, 'other'))
            """, tuple(params))
            gender_data = dict(cur.fetchall())
            male_count = gender_data.get('male', 0) + gender_data.get('m', 0)
            female_count = gender_data.get('female', 0) + gender_data.get('f', 0)
            other_count = total_admissions - male_count - female_count
            
            # Calculate percentages
            def percent(count):
                return round((count / total_admissions) * 100, 2) if total_admissions else 0

            male_percent = percent(male_count)
            female_percent = percent(female_count)
            other_percent = percent(other_count)
        
            return KPISummaryResponse(
                total_admissions=total_admissions,
                male_count=male_count,
                male_percent=f'{male_percent}%',
                female_count=female_count,
                female_percent=f'{female_percent}%',
                other_count=other_count,
                other_percent=f'{other_percent}%'
            )
            
        finally:
            cur.close()
            conn.close()
    
    @staticmethod
    def get_admission_trend(
        client_id: str,
        academic_session_id: Optional[str] = None,
        course_id: Optional[str] = None,
        class_id: Optional[str] = None,
        division_id: Optional[str] = None,
        user_id: Optional[str] = None,
        admission_id: Optional[str] = None
    ) -> AdmissionTrendResponse:
        """
        Get admission trend analysis.
        Returns trend grouped by division, class, or course depending on filters.
        """
        filters, params = AdmissionReportService._build_base_filters(
            client_id=client_id,
            academic_session_id=academic_session_id,
            course_id=course_id,
            class_id=class_id,
            division_id=division_id,
            user_id=user_id,
            admission_id=admission_id
        )

        if division_id:
            select_fields = "COALESCE(division, 'Not Specified') AS division, COUNT(*)"
            group_by = "division"
            label_field = "division"
            order_by = "division"
        elif class_id:
            select_fields = "COALESCE(division, 'Not Specified') AS division, COUNT(*)"
            group_by = "division"
            label_field = "division"
            order_by = "division"
        elif course_id:
            select_fields = "class_id, COALESCE(class_name, 'Not Specified') AS class_name, COUNT(*)"
            group_by = "class_id, class_name"
            label_field = "class_name"
            order_by = "class_name"
        else:
            select_fields = "course_id, COALESCE(course_name, 'Not Specified') AS course_name, COUNT(*)"
            group_by = "course_id, course_name"
            label_field = "course_name"
            order_by = "course_name"

        where_sql = "WHERE " + " AND ".join(filters) if filters else ""

        query = f"""
            SELECT {select_fields}
            FROM addmission_report
            {where_sql}
            GROUP BY {group_by}
            ORDER BY {order_by}
        """

        conn = get_connection()
        cur = conn.cursor()
        try:
            cur.execute(query, tuple(params))
            rows = cur.fetchall()
            trend_data = []
            for row in rows:
                if label_field == "division":
                    trend_data.append(AdmissionTrendItem(
                        division_name=row[0],
                        admission_count=row[1]
                    ))
                elif label_field == "class_name":
                    trend_data.append(AdmissionTrendItem(
                        class_name=row[1],
                        admission_count=row[2]
                    ))
                elif label_field == "course_name":
                    trend_data.append(AdmissionTrendItem(
                        course_name=row[1],
                        admission_count=row[2]
                    ))
            return AdmissionTrendResponse(trend_data=trend_data)
        finally:
            cur.close()
            conn.close()
    
    @staticmethod
    def get_admission_funnel(
        client_id: str,
        academic_session_id: Optional[str] = None,
        course_id: Optional[str] = None,
        class_id: Optional[str] = None,
        division_id: Optional[str] = None,
        user_id: Optional[str] = None,
        admission_id: Optional[str] = None
    ) -> AdmissionFunnelResponse:
        """Get admission funnel analysis"""
        
        filters, params = AdmissionReportService._build_base_filters(
            client_id=client_id,
            academic_session_id=academic_session_id,
            course_id=course_id,
            class_id=class_id,
            division_id=division_id,
            user_id=user_id,
            admission_id=admission_id
        )
        
        where_sql = "WHERE " + " AND ".join(filters) if filters else ""
        
        conn = get_connection()
        cur = conn.cursor()
        
        try:
            query = f"""
                SELECT status, COUNT(*) 
                FROM addmission_report
                {where_sql}
                GROUP BY status
                ORDER BY 
                    CASE 
                        WHEN status = 'draft' THEN 1
                        WHEN status = 'confirmed' THEN 2
                        WHEN status = 'pending' THEN 3
                        WHEN status = 'rejected' THEN 4
                        WHEN status = 'canceled' THEN 5
                        ELSE 5
                    END
            """
            
            cur.execute(query, tuple(params))
            
            funnel_data = []
            for row in cur.fetchall():
                funnel_data.append(AdmissionFunnelItem(
                    stage=row[0].title(),
                    count=row[1],
                    status=row[0]
                ))
            
            return AdmissionFunnelResponse(funnel_data=funnel_data)
            
        finally:
            cur.close()
            conn.close()
    
    @staticmethod
    def get_admission_type_distribution(
        client_id: str,
        academic_session_id: Optional[str] = None,
        course_id: Optional[str] = None,
        class_id: Optional[str] = None,
        division_id: Optional[str] = None,
        user_id: Optional[str] = None,
        admission_id: Optional[str] = None
    ) -> AdmissionTypeResponse:
        """Get admission type (internal/external) distribution"""
        
        filters, params = AdmissionReportService._build_base_filters(
            client_id=client_id,
            academic_session_id=academic_session_id,
            course_id=course_id,
            class_id=class_id,
            division_id=division_id,
            user_id=user_id,
            admission_id=admission_id
        )
        
        where_sql = "WHERE " + " AND ".join(filters) if filters else ""
        
        conn = get_connection()
        cur = conn.cursor()
        
        try:
            query = f"""
                SELECT 
                    COALESCE(addmission_type::text, 'Unknown') AS admission_type,
                    COUNT(*) as count,
                    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) as percentage
                FROM addmission_report
                {where_sql}
                GROUP BY addmission_type
                ORDER BY count DESC
            """
            
            cur.execute(query, tuple(params))
            
            type_data = []
            for row in cur.fetchall():
                type_data.append(AdmissionTypeItem(
                    admission_type=row[0],
                    count=row[1],
                    percentage=float(row[2])
                ))
            
            return AdmissionTypeResponse(admission_type_data=type_data)
            
        finally:
            cur.close()
            conn.close()
    
    @staticmethod
    def get_category_distribution(
        client_id: str,
        academic_session_id: Optional[str] = None,
        course_id: Optional[str] = None,
        class_id: Optional[str] = None,
        division_id: Optional[str] = None,
        user_id: Optional[str] = None,
        admission_id: Optional[str] = None
    ) -> CategoryDistributionResponse:
        """Get category distribution analysis"""

        filters, params = AdmissionReportService._build_base_filters(
            client_id=client_id,
            academic_session_id=academic_session_id,
            course_id=course_id,
            class_id=class_id,
            division_id=division_id,
            user_id=user_id,
            admission_id=admission_id
        )
        
        where_sql = "WHERE " + " AND ".join(filters) if filters else ""
        
        conn = get_connection()
        cur = conn.cursor()
        
        try:
            query = f"""
                SELECT 
                    COALESCE(category::text, 'Unknown') as category,
                    COUNT(*) as count,
                    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) as percentage
                FROM addmission_report
                {where_sql}
                GROUP BY category
                ORDER BY count DESC
            """
            
            cur.execute(query, tuple(params))
            
            category_data = []
            for row in cur.fetchall():
                category_data.append(CategoryDistributionItem(
                    category=row[0],
                    count=row[1],
                    percentage=float(row[2])
                ))

            return CategoryDistributionResponse(category_distribution=category_data)
            
        finally:
            cur.close()
            conn.close()
    
    