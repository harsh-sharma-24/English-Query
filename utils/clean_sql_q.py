
def clean_sql(sql: str) -> str:
    """
    Removes Markdown formatting from generated SQL.
    """
    sql = sql.strip()
    if sql.startswith("```sql"):
        sql = sql[len("```sql"):].strip()
    if sql.startswith("```"):
        sql = sql[3:].strip()
    if sql.endswith("```"):
        sql = sql[:-3].strip()
    return sql
