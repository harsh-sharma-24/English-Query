import mysql.connector
import os                  
from dotenv import load_dotenv 

load_dotenv()

def get_connection():
   
    return mysql.connector.connect(
        
        host=os.getenv('DB_HOST'),
        user=os.getenv('DB_USER'),
        password=os.getenv('DB_PASSWORD'),
        database=os.getenv('DB_NAME')
    )

def execute_query(query, params=None, fetch=True):
    
    conn = get_connection()
    cursor = conn.cursor(dictionary=True) 
    try:
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        
        if query.strip().upper().startswith("SELECT") or query.strip().upper().startswith("DESCRIBE"):
            result = cursor.fetchall()  
        else:
            conn.commit()
            result = None
        
        return result
    except Exception as e:
        conn.rollback()
        print(f"Database Error: {e}") 
        raise e
    finally:
        cursor.close()
        conn.close()