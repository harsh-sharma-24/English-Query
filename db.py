import mysql.connector
import os
from dotenv import load_dotenv

load_dotenv()

ssl_cert_path = os.path.join(os.path.dirname(__file__), 'DigiCertGlobalRootG2.crt.pem')

def get_connection():
    """ Establishes a secure connection to the database using environment variables and SSL. """
    try:
        connection = mysql.connector.connect(
            host=os.getenv('DB_HOST'),
            user=os.getenv('DB_USER'),
            password=os.getenv('DB_PASSWORD'),
            database=os.getenv('DB_NAME'),
            
            ssl_ca=ssl_cert_path,
            ssl_disabled=False
        )
        return connection
    except mysql.connector.Error as err:
        print(f"DATABASE CONNECTION ERROR: {err}")
        return None

def execute_query(query, params=None):
    """ Executes a query using a secure connection and handles errors. """
    conn = get_connection()
    if conn is None:
        return None
        
    cursor = conn.cursor(dictionary=True) 
    try:
        cursor.execute(query, params)
        if query.strip().upper().startswith(("SELECT", "DESCRIBE")):
            result = cursor.fetchall()  
        else:
            conn.commit()
            result = None
        
        return result
    except Exception as e:
        conn.rollback()
        print(f"DATABASE QUERY ERROR: {e}")
        return None
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()