from db.connection import get_connection
from utils.postgres_utils import get_all_views
from typing import Optional

def fetch_data_from_view(
    view_name: str,
    limit: Optional[int],
    offset: int,
    client_id: Optional[str] = None
):
    conn = get_connection()
    cur = conn.cursor()

    views = get_all_views(cur)
    if view_name not in views:
        cur.close()
        conn.close()
        return {"error": f"View '{view_name}' not found or is not a view."}

    # Check for columns in the view
    cur.execute(f'SELECT * FROM public."{view_name}" LIMIT 0')
    columns = [desc[0] for desc in cur.description]

    # WHERE clause for client_id only
    where_clauses = []
    params = []

    if client_id:
        where_clauses.append("client_id = %s")
        params.append(client_id)

    where_clause = f" WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

    # Total rows
    cur.execute(f'SELECT COUNT(*) FROM public."{view_name}"' + where_clause, tuple(params))
    total_rows = cur.fetchone()[0]

    # Data fetch with pagination
    paginated_query = f'SELECT * FROM public."{view_name}"' + where_clause + ' LIMIT %s OFFSET %s'
    cur.execute(paginated_query, tuple(params + [limit, offset]))

    columns = [desc[0] for desc in cur.description]
    data = [dict(zip(columns, row)) for row in cur.fetchall()]

    result = {
        "rows": data,
        "total_rows": total_rows,
        "limit": limit,
        "offset": offset
    }

    cur.close()
    conn.close()
    return result
