import pandas as pd
from db import get_connection

def create_table_from_csv(file_stream, table_name):
    """
    Reads a CSV from an in-memory file stream, creates a database table
    and inserts the data efficiently
    """
    try:
        df = pd.read_csv(file_stream)
        
        if df.empty:
            raise ValueError("CSV file is empty or unreadable")

        df.columns = df.columns.str.replace(r'[^0-9a-zA-Z_]', '', regex=True)

        conn = get_connection()
        cursor = conn.cursor()

        columns_with_types = ", ".join([f"`{col}` TEXT" for col in df.columns])
        create_table_query = f"CREATE TABLE IF NOT EXISTS `{table_name}` ({columns_with_types})"
        cursor.execute(create_table_query)

        quoted_columns = ", ".join([f"`{col}`" for col in df.columns])
        placeholders = ", ".join(["%s"] * len(df.columns))
        insert_query = f"INSERT INTO `{table_name}` ({quoted_columns}) VALUES ({placeholders})"

        data_to_insert = [tuple(row) for row in df.itertuples(index=False, name=None)]
        
        if not data_to_insert:
            print(f"Warning: No data rows found in CSV. Table '{table_name}' was created but is empty.")
        else:
            cursor.executemany(insert_query, data_to_insert)

        conn.commit()
        cursor.close()
        conn.close()

        print(f"✅ Table '{table_name}' created with {len(df)} rows")
        return table_name, df

    except Exception as e:
        print(f"❌ Error in create_table_from_csv: {e}")
        raise