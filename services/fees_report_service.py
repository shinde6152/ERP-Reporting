from typing import List, Dict, Any, Tuple, Optional
from db.connection import get_connection
from models.fees_report import FeesReportFilters, PaginationParams, ReportType

class FeesReportService:
    TABLE_NAME = 'public.fees_report'
    INSTALLMENTS_TABLE_NAME = 'public.fees_installments_report'
    MISC_PAYMENTS_TABLE_NAME = 'public.misc_payments_report'
    
    def __init__(self):
        self.required_client_id_filters = [
            'class', 'template_id', 'course', 'addmission_id', 
            'template_type_id', 'academic_sessions', 'division_id'
        ]
    
    def validate_filters(self, filters: FeesReportFilters) -> None:
        """Validate that client_id is provided when other filters are used"""
        filter_dict = filters.dict(exclude_none=True)
        
        filter_mapping = {
            'user_id': 'addmission_id',
            'class_id': 'class',
            'course_id': 'course',
            'division_id': 'division_id',
            'admission_id': 'addmission_id',
            'academic_session_id': 'academic_sessions'
        }
        
        requires_client_id = False
        for field in filter_mapping.items():
            if filter_dict.get(field):
                requires_client_id = True
                break
        
        for field in ['division_id']:
            if filter_dict.get(field):
                requires_client_id = True
                break
        
        if requires_client_id and not filters.client_id:
            raise ValueError(
                "client_id is required when using class_id, user_id, admission_id, "
                "course_id, academic_session_id or division_id as filters"
            )

    def get_table_columns(self, table_name: str) -> List[str]:
        """Get available columns from the specified table"""
        try:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute(f'SELECT * FROM {table_name} LIMIT 0')
            columns = [desc[0] for desc in cur.description]
            cur.close()
            conn.close()
            return columns
        except Exception:
            return []
    
    
    def build_where_clause(self, filters: FeesReportFilters, columns: List[str]) -> Tuple[str, List[Any]]:
        """Build WHERE clause and parameters for SQL query"""
        where_clauses = []
        params = []
        
        filter_mapping = {
            'client_id': filters.client_id,
            'user_id': filters.user_id,
            'academic_sessions': filters.academic_session_id,
            'class': filters.class_id,  
            'course': filters.course_id,
            'division_id': filters.division_id,
            'addmission_id': filters.admission_id  
        }
        
        for column, value in filter_mapping.items():
            if value and column in columns:
                where_clauses.append(f"{column} = %s")
                params.append(value)
        
        
        if filters.start_date and filters.end_date and "updated_at" in columns:
            where_clauses.append("DATE(updated_at) BETWEEN %s AND %s")
            params.extend([filters.start_date, filters.end_date])
        
        where_sql = " WHERE " + " AND ".join(where_clauses) if where_clauses else ""
        return where_sql, params
    
    def build_installments_where_clause(self, filters: FeesReportFilters, columns: List[str]) -> Tuple[str, List[Any]]:
        """Build WHERE clause and parameters for installments SQL query"""
        where_clauses = []
        params = []
        
        filter_mapping = {
            'client_id': filters.client_id,
            'class': filters.class_id,  
            'course': filters.course_id,  
            'addmission_id': filters.user_id or filters.admission_id,  
            'division_id': filters.division_id,
            'academic_session': filters.academic_session_id,
        }
        
        for column, value in filter_mapping.items():
            if value and column in columns:
                where_clauses.append(f"{column} = %s")
                params.append(value)
        
        if filters.start_date and filters.end_date and "payment_date" in columns:
            where_clauses.append("DATE(payment_date) BETWEEN %s AND %s")
            params.extend([filters.start_date, filters.end_date])
        
        where_sql = " WHERE " + " AND ".join(where_clauses) if where_clauses else ""
        return where_sql, params
    
    def build_misc_where_clause(self, filters: FeesReportFilters, columns: List[str]) -> Tuple[str, List[Any]]:
        """Build WHERE clause and parameters for misc payments SQL query"""
        where_clauses = []
        params = []
        
        if filters.client_id:
            where_clauses.append("client_id = %s")
            params.append(filters.client_id)

        if filters.start_date and filters.end_date and "payment_date" in columns:
            where_clauses.append("DATE(payment_date) BETWEEN %s AND %s")
            params.extend([filters.start_date, filters.end_date])
        
        where_sql = " WHERE " + " AND ".join(where_clauses) if where_clauses else ""
        return where_sql, params

    def get_count(self, filters: FeesReportFilters, type: ReportType = None) -> int:
        """Get count of unique addmission_id based on filters"""
        if type == ReportType.MISC:
            columns = self.get_table_columns(self.MISC_PAYMENTS_TABLE_NAME)
            where_sql, params = self.build_misc_where_clause(filters, columns)
            conn = get_connection()
            cur = conn.cursor()
            try:
                cur.execute(f'SELECT count(*) FROM {self.MISC_PAYMENTS_TABLE_NAME}{where_sql}', tuple(params))
                count = cur.fetchone()[0]
                return count
            finally:
                cur.close()
                conn.close()
        else:
            table_name = self.TABLE_NAME
            columns = self.get_table_columns(table_name)
            if type == ReportType.AGGREGATED:
                where_sql, params = self.build_where_clause(filters, columns)
            elif type == ReportType.CANCELED:
                where_sql, params = self.build_where_clause(filters, columns)
                where_sql += " AND admission_status = 'canceled'"
            elif type == ReportType.UNPAID:
                where_sql, params = self.build_where_clause(filters, columns)
                unpaid_conditions = []
                if where_sql:
                    unpaid_conditions.append(where_sql[6:])  
                unpaid_conditions.append("updated_at IS NULL")
                unpaid_conditions.append("status IS NULL")
                where_sql = " WHERE " + " AND ".join(unpaid_conditions)
            else:
                where_sql, params = self.build_where_clause(filters, columns)

            conn = get_connection()
            cur = conn.cursor()
            try:
                cur.execute(f'SELECT COUNT(DISTINCT addmission_id) FROM {table_name}{where_sql}', tuple(params))
                count = cur.fetchone()[0]
                return count
            finally:
                cur.close()
                conn.close()
    
    

    def get_aggregated_data(self, filters: FeesReportFilters, pagination: PaginationParams) -> Dict[str, Any]:
        """Get aggregated fees data grouped by addmission_id"""
        columns = self.get_table_columns(self.TABLE_NAME)
        where_sql, params = self.build_where_clause(filters, columns)
        offset = (pagination.page_number - 1) * pagination.limit

        conn = get_connection()
        cur = conn.cursor()

        try:
            
            total_rows = self.get_count(filters, type=ReportType.AGGREGATED)

            query = f'''
                WITH aggre AS (
                    SELECT
                        addmission_id,
                        template_id,
                        MAX(prn_no) AS prn_no,
                        MAX(registration_id) AS registration_id,
                        MAX(course_name) AS course_name,
                        MAX(class_name) AS class_name,
                        MAX(total_amount) AS total_amount,
                        SUM(paid_amount) AS paid_amount,
                        MIN(expected_pending_amount) AS pending_amount,
                        MAX(student_name) AS student_name,
                        MAX(division) AS division,
                        MAX(mode_of_payment) AS mode_of_payment,
                        MAX(status) AS received,
                        CASE
                            WHEN MIN(expected_pending_amount) <= 0 THEN 'paid'
                            ELSE 'pending'
                        END AS status,
                        MAX(updated_at) AS payment_date
                    FROM {self.TABLE_NAME}
                    {where_sql}
                    GROUP BY addmission_id, template_id
                )
                SELECT
                    addmission_id,
                    MIN(prn_no) AS prn_no,
                    MIN(registration_id) AS registration_id,
                    MIN(template_id::text) AS template_id,
                    MAX(course_name) AS course_name,
                    MAX(class_name) AS class_name,
                    SUM(total_amount) AS total_amount,
                    SUM(paid_amount) AS paid_amount,
                    SUM(total_amount - paid_amount) AS pending_amount,
                    MAX(student_name) AS student_name,
                    MAX(division) AS division,
                    MIN(mode_of_payment) AS mode_of_payment,
                    MIN(received) AS received,
                    CASE
                        WHEN SUM(total_amount - paid_amount) <= 0 THEN 'paid'
                        ELSE 'pending'
                    END AS status,
                    MAX(payment_date) AS payment_date
                FROM aggre
                GROUP BY addmission_id
                ORDER BY MAX(payment_date) DESC, addmission_id ASC
                LIMIT %s OFFSET %s
            '''

            cur.execute(query, tuple(params + [pagination.limit, offset]))
            rows = [dict(zip([col[0] for col in cur.description], row)) for row in cur.fetchall()]

            return {
                "rows": rows,
                "total_rows": total_rows,
                "limit": pagination.limit,
                "offset": offset,
                "page_number": pagination.page_number,
                "total_pages": (total_rows + pagination.limit - 1) // pagination.limit
            }

        finally:
            cur.close()
            conn.close()
    
    def get_installments_data(self, filters: FeesReportFilters, pagination: PaginationParams) -> Dict[str, Any]:
        """Get installments data from fees_installments_report view"""
        columns = self.get_table_columns(self.INSTALLMENTS_TABLE_NAME)
        where_sql, params = self.build_installments_where_clause(filters, columns)
        offset = (pagination.page_number - 1) * pagination.limit
        
        conn = get_connection()
        cur = conn.cursor()
        
        try:
            
            cur.execute(f'SELECT COUNT(*) FROM {self.INSTALLMENTS_TABLE_NAME}{where_sql}', tuple(params))
            total_rows = cur.fetchone()[0]
            
            query = f'''
                SELECT 
                    addmission_id,
                    course_name,
                    class_name,
                    paid_amount,
                    student_name,
                    session as academic_year,
                    type as template_type,
                    division,
                    type_of_mode as mode_of_payment,
                    status as received,
                    status,
                    installment_id as installments_no,
                    payment_date,
                    client_payment_provider as sources
                FROM {self.INSTALLMENTS_TABLE_NAME}
                {where_sql} 
                ORDER BY payment_date DESC  
                LIMIT %s OFFSET %s
            '''
            cur.execute(query, tuple(params + [pagination.limit, offset]))
            rows = [dict(zip([col[0] for col in cur.description], row)) for row in cur.fetchall()]
            
            return {
                "rows": rows,
                "total_rows": total_rows,
                "limit": pagination.limit,
                "offset": offset,
                "page_number": pagination.page_number,
                "total_pages": (total_rows + pagination.limit - 1) // pagination.limit
            }
            
        finally:
            cur.close()
            conn.close()
    
    def get_totals_summary(self, filters: FeesReportFilters) -> Dict[str, Any]:
        """Get total amounts, paid amounts, and pending amounts based on filters"""
        columns = self.get_table_columns(self.TABLE_NAME)
        where_sql, params = self.build_where_clause(filters, columns)
        without_date_filters = filters.copy()
        without_date_filters.start_date, without_date_filters.end_date = None, None
        total_where_sql, total_params = self.build_where_clause(without_date_filters, columns)

        conn = get_connection()
        cur = conn.cursor()

        try:
            query = f"""
                WITH total AS (
                    SELECT
                        addmission_id,
                        template_id,
                        MAX(total_amount) AS total_amount
                    FROM {self.TABLE_NAME}
                    {total_where_sql}
                    GROUP BY addmission_id, template_id
                ),
                paid AS (
                    SELECT
                        addmission_id,
                        template_id,
                        SUM(paid_amount) AS paid_amount
                    FROM {self.TABLE_NAME}
                    {where_sql}
                    GROUP BY addmission_id, template_id
                ),
                aggre AS (
                    SELECT
                        t.addmission_id,
                        t.template_id,
                        t.total_amount,
                        COALESCE(p.paid_amount, 0) AS paid_amount,
                        t.total_amount - COALESCE(p.paid_amount, 0) AS pending_amount
                    FROM total t
                    LEFT JOIN paid p ON t.addmission_id = p.addmission_id AND t.template_id = p.template_id
                )
                SELECT
                    COALESCE(SUM(total_amount), 0) AS total_amount,
                    COALESCE(SUM(paid_amount), 0) AS paid_amount,
                    COALESCE(SUM(pending_amount), 0) AS pending_amount
                FROM aggre;
            """
            cur.execute(query, tuple(total_params + params))
            row = cur.fetchone()
            return {
                "total_amount": float(row[0]),
                "paid_amount": float(row[1]),
                "pending_amount": float(row[2])
            }
        except Exception as e:
            return {"error": str(e)}
        finally:
            cur.close()
            conn.close()
    
    def get_payment_summary(self, filters: FeesReportFilters) -> List[Dict[str, Any]]:
        """Get payment summary by source from fees_installments_report view"""
        columns = self.get_table_columns(self.INSTALLMENTS_TABLE_NAME)
        where_sql, params = self.build_installments_where_clause(filters, columns)
        
        conn = get_connection()
        cur = conn.cursor()
        
        try:
            query = f'''
                SELECT 
                    COALESCE(client_payment_provider, 'Unknown') as source, 
                    COALESCE(SUM(paid_amount), 0) as total_collected
                FROM {self.INSTALLMENTS_TABLE_NAME}
                {where_sql}
                GROUP BY client_payment_provider
                ORDER BY total_collected DESC
            '''
            cur.execute(query, tuple(params))
            
            return [
                {"source": row[0], "total_collected": float(row[1])}
                for row in cur.fetchall()
            ]
            
        except Exception:
            return []
        finally:
            cur.close()
            conn.close()
    
    def get_payment_mode_summary(self, filters: FeesReportFilters) -> List[Dict[str, Any]]:
        """Get payment summary by mode of payment from fees_installments_report view"""
        columns = self.get_table_columns(self.INSTALLMENTS_TABLE_NAME)
        where_sql, params = self.build_installments_where_clause(filters, columns)
        
        conn = get_connection()
        cur = conn.cursor()
        
        try:
            query = f'''
                SELECT 
                    COALESCE(type_of_mode, 'Unknown') as mode_of_payment, 
                    COALESCE(SUM(paid_amount), 0) as total_collected
                FROM {self.INSTALLMENTS_TABLE_NAME}
                {where_sql}
                GROUP BY type_of_mode
                ORDER BY total_collected DESC
            '''
            cur.execute(query, tuple(params))
            
            return [
                {"mode_of_payment": row[0], "total_collected": float(row[1])}
                for row in cur.fetchall()
            ]
            
        except Exception:
            return []
        finally:
            cur.close()
            conn.close()
    
    def get_course_wise_summary(self, filters: FeesReportFilters) -> List[Dict[str, Any]]:
        """
        Get course-wise summary, matching aggregation logic to get_aggregated_data and get_totals_summary.
        """
        columns = self.get_table_columns(self.TABLE_NAME)
        where_sql, params = self.build_where_clause(filters, columns)
        without_date_filters = filters.copy()
        without_date_filters.start_date, without_date_filters.end_date = None, None
        total_where_sql, total_params = self.build_where_clause(without_date_filters, columns)

        conn = get_connection()
        cur = conn.cursor()

        try:
            query = f"""
                WITH total AS (
                    SELECT
                        addmission_id,
                        template_id,
                        MAX(course_name) AS course_name,
                        MAX(total_amount) AS total_amount
                    FROM {self.TABLE_NAME}
                    {total_where_sql}
                    GROUP BY addmission_id, template_id
                ),
                paid AS (
                    SELECT
                        addmission_id,
                        template_id,
                        SUM(paid_amount) AS paid_amount
                    FROM {self.TABLE_NAME}
                    {where_sql}
                    GROUP BY addmission_id, template_id
                ),
                aggre AS (
                    SELECT
                        t.addmission_id,
                        t.template_id,
                        t.course_name,
                        t.total_amount,
                        COALESCE(p.paid_amount, 0) AS paid_amount,
                        t.total_amount - COALESCE(p.paid_amount, 0) AS pending_amount
                    FROM total t
                    LEFT JOIN paid p ON t.addmission_id = p.addmission_id AND t.template_id = p.template_id
                )
                SELECT
                    MAX(course_name) AS course_name,
                    COALESCE(SUM(total_amount), 0) AS total_amount,
                    COALESCE(SUM(paid_amount), 0) AS total_paid,
                    COALESCE(SUM(pending_amount), 0) AS pending_amount
                FROM aggre
                GROUP BY course_name
                ORDER BY course_name
            """
            cur.execute(query, tuple(total_params+params))
            return [
                {
                    "course_name": row[0],
                    "total_amount": float(row[1]),
                    "total_paid": float(row[2]),
                    "pending_amount": float(row[3])
                }
                for row in cur.fetchall()
            ]
        except Exception:
            return []
        finally:
            cur.close()
            conn.close()
    
    def get_unpaid_fees_data(self, filters: FeesReportFilters, pagination: PaginationParams) -> Dict[str, Any]:
        """Get data for unpaid fees, matching aggregation logic to get_aggregated_data."""

        columns = self.get_table_columns(self.TABLE_NAME)
        without_date_filters = filters.copy()
        without_date_filters.start_date, without_date_filters.end_date = None, None
        total_where_sql, total_params = self.build_where_clause(without_date_filters, columns)
        offset = (pagination.page_number - 1) * pagination.limit

        
        unpaid_conditions = []
        if total_where_sql:
            unpaid_conditions.append(total_where_sql[6:])  
        unpaid_conditions.append("updated_at IS NULL")
        unpaid_conditions.append("status IS NULL")
        final_where_sql = " WHERE " + " AND ".join(unpaid_conditions)

        conn = get_connection()
        cur = conn.cursor()

        try:

            total_rows = self.get_count(filters, type=ReportType.UNPAID)
            
            query_kpi= f"""
                SELECT
                    SUM(total_amount) AS total_amount
                FROM {self.TABLE_NAME}
                {final_where_sql}
                """
            cur.execute(query_kpi, tuple(total_params))
            kpi = cur.fetchall()

            query = f"""
                SELECT
                    addmission_id,
                    MAX(prn_no) AS prn_no,
                    MAX(registration_id) AS registration_id,
                    MAX(course_name) AS course_name,
                    MAX(class_name) AS class_name,
                    SUM(total_amount) AS total_amount,
                    MAX(student_name) AS student_name,
                    MAX(division) AS division,
                    CASE
                        WHEN SUM(total_amount - paid_amount) <= 0 THEN 'paid'
                        ELSE 'pending'
                    END AS status
                FROM {self.TABLE_NAME}
                {final_where_sql}
                GROUP BY addmission_id
                ORDER BY addmission_id ASC
                LIMIT %s OFFSET %s
            """
            cur.execute(query, tuple(total_params + [pagination.limit, offset]))
            rows = [dict(zip([col[0] for col in cur.description], row)) for row in cur.fetchall()]

            return {
                "kpi": kpi[0][0] if kpi else 0,
                "rows": rows,
                "total_rows": total_rows,
                "limit": pagination.limit,
                "offset": offset,
                "page_number": pagination.page_number,
                "total_pages": (total_rows + pagination.limit - 1) // pagination.limit
            }
        finally:
            cur.close()
            conn.close()

    def get_misc_payments_summary(self, filters: FeesReportFilters) -> List[Dict[str, Any]]:
        """Get summary of miscellaneous payments, matching aggregation logic to get_aggregated_data."""
        
        columns = self.get_table_columns(self.MISC_PAYMENTS_TABLE_NAME)
        where_sql, params = self.build_misc_where_clause(filters, columns)

        conn = get_connection()
        cur = conn.cursor()

        try:
            query = f'''
                SELECT 
                    COALESCE(type::text, 'Unknown') as type,
                    COALESCE(SUM(amount), 0) as total_collected
                FROM {self.MISC_PAYMENTS_TABLE_NAME}
                {where_sql}
                GROUP BY type
                ORDER BY total_collected DESC
            '''
            cur.execute(query, tuple(params))
            rows = cur.fetchall()
            total_collection = sum(float(row[1]) for row in rows)
            data = [
                {
                    "type": row[0],
                    "total_collected": float(row[1])
                }
                for row in rows
            ]
            return [
                {
                    "total_pending_amount": total_collection,
                    "data": data
                }
            ]

        except Exception:
            return []
        finally:
            cur.close()
            conn.close()

    def get_misc_payments_data(self, filters: FeesReportFilters, pagination: PaginationParams) -> Dict[str, Any]:
        """Get data for miscellaneous payments, matching aggregation logic to get_aggregated_data."""
        
        columns = self.get_table_columns(self.MISC_PAYMENTS_TABLE_NAME)
        where_sql, params = self.build_misc_where_clause(filters, columns)
        offset = (pagination.page_number - 1) * pagination.limit
        
        conn = get_connection()
        cur = conn.cursor()
        
        try:
            
            total_rows = self.get_count(filters, ReportType.MISC)
            
            query = f'''
                SELECT *
                FROM {self.MISC_PAYMENTS_TABLE_NAME}
                {where_sql} 
                ORDER BY DATE(payment_date) DESC
                LIMIT %s OFFSET %s
            '''
            cur.execute(query, tuple(params + [pagination.limit, offset]))
            rows = [dict(zip([col[0] for col in cur.description], row)) for row in cur.fetchall()]
            
            return {
                "rows": rows,
                "total_rows": total_rows,
                "limit": pagination.limit,
                "offset": offset,
                "page_number": pagination.page_number,
                "total_pages": (total_rows + pagination.limit - 1) // pagination.limit
            }
            
        finally:
            cur.close()
            conn.close()

    def get_canceled_admissions_fees(self, filters: FeesReportFilters, pagination: PaginationParams) -> List[Dict[str, Any]]:
        """Get canceled admissions based on filters"""
        columns = self.get_table_columns(self.TABLE_NAME)
        where_sql, params = self.build_where_clause(filters, columns)
        offset = (pagination.page_number - 1) * pagination.limit

        conn = get_connection()
        cur = conn.cursor()

        try:
            total_rows = self.get_count(filters, type=ReportType.CANCELED)
            query = f"""
                SELECT
                    COALESCE(SUM(paid_amount), 0) AS paid_amount
                FROM {self.TABLE_NAME}
                {where_sql}
                AND admission_status = 'canceled'
            """
            cur.execute(query, tuple(params))
            sum_of_paid_amount = cur.fetchone()

            query_data = f'''
                WITH aggre AS (
                    SELECT
                        addmission_id,
                        template_id,
                        MAX(prn_no) AS prn_no,
                        MAX(registration_id) AS registration_id,
                        MAX(course_name) AS course_name,
                        MAX(class_name) AS class_name,
                        SUM(paid_amount) AS paid_amount,
                        MAX(student_name) AS student_name,
                        MAX(division) AS division,
                        MAX(mode_of_payment) AS mode_of_payment,
                        MAX(updated_at) AS payment_date,
                        MAX(canceled_admission_date) AS cancellation_date
                    FROM {self.TABLE_NAME}
                    {where_sql}
                    AND admission_status = 'canceled'
                    GROUP BY addmission_id, template_id
                )
                SELECT
                    addmission_id,
                    MIN(prn_no) AS prn_no,
                    MIN(registration_id) AS registration_id,
                    MIN(template_id::text) AS template_id,
                    MAX(course_name) AS course_name,
                    MAX(class_name) AS class_name,
                    SUM(paid_amount) AS paid_amount,
                    MAX(student_name) AS student_name,
                    MAX(division) AS division,
                    MIN(mode_of_payment) AS mode_of_payment,
                    MAX(payment_date) AS payment_date,
                    MAX(cancellation_date) AS cancellation_date
                FROM aggre
                GROUP BY addmission_id
                ORDER BY MAX(payment_date) DESC, addmission_id ASC
                LIMIT %s OFFSET %s
            '''
            cur.execute(query_data, tuple(params + [pagination.limit, offset]))
            rows = [dict(zip([col[0] for col in cur.description], row)) for row in cur.fetchall()]
            return {
                "canceled_admissions_fees_paid": float(sum_of_paid_amount[0]),
                "rows": rows,
                "total_rows": total_rows,
                "limit": pagination.limit,
                "offset": (pagination.page_number - 1) * pagination.limit,
                "page_number": pagination.page_number,
                "total_pages": (total_rows + pagination.limit - 1) // pagination.limit
            }
        finally:
            cur.close()
            conn.close()