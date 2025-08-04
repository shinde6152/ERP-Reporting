def get_all_views(cursor):
    cursor.execute("""
        SELECT table_name
        FROM information_schema.views
        WHERE table_schema = 'public'
    """)
    return [row[0] for row in cursor.fetchall()]
