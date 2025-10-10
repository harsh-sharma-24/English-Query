from flask import Flask, request, jsonify,render_template
from werkzeug.utils import secure_filename
import os
from db import get_connection, execute_query
from utils.create_table_f_csv import create_table_from_csv
from utils.clean_sql_q import clean_sql
from utils.hash import hash_password
from utils.save_file import save_file
from utils.query_generator import generate_sql  
from utils.encrypt import encrypt,decrypt
import mysql.connector
import decimal
from dotenv import load_dotenv
load_dotenv()


app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'user_uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# --- Routes ---
"""
/ = index.html
/dashboard.html = dashboard.html
/api/get_tables = get the tables 
/signup = signup
/login = login
/upload_database = upload database credentials 
/upload_csv = upload a csv file and convert it into sql database
/query_sql_table = perform the sql query search on the csv table 
/query_sql_database = perform the sql query search on the database
"""

@app.route("/")
def index():
    """Serves the login/signup page."""
    return render_template("index.html")
@app.route('/login.html')
def login_page():
    """Serves the login page."""
    return render_template('login.html')
@app.route("/dashboard.html")
def dashboard():
    """Serves the main dashboard page."""
    return render_template("dashboard.html")

@app.route("/api/get_tables", methods=["POST"])
def get_tables():
    """Fetches all existing tables for a verified user."""
    user_id = request.form.get("user_id")
    password = request.form.get("password")

    if not user_id or not password:
        return jsonify({"error": "Missing credentials"}), 400

    password_hash = hash_password(password)
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT user_id FROM Users WHERE user_id=%s AND password_hash=%s", (user_id, password_hash))
    user = cursor.fetchone()

    if not user:
        cursor.close()
        conn.close()
        return jsonify({"error": "Invalid credentials"}), 401

    cursor.execute(
        "SELECT file_name, table_name FROM UserFiles WHERE user_id = %s ORDER BY upload_time DESC", 
        (user_id,)
    )
    tables = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return jsonify(tables)

@app.route("/api/get_connections", methods=["POST"])
def get_connections():
    user_id = request.form.get("user_id")
    password = request.form.get("password")
    if not user_id or not password:
        return jsonify({"error": "Missing credentials"}), 400

    password_hash = hash_password(password)
    user = execute_query(
        "SELECT user_id FROM Users WHERE user_id=%s AND password_hash=%s",
        (user_id, password_hash)
    )

    if not user:
        return jsonify({"error": "Invalid credentials"}), 401
    
    connections = execute_query(
        "SELECT connection_id, connection_name FROM DatabaseCred WHERE user_id = %s ORDER BY created_at DESC",
        (user_id,)
    )
    return jsonify(connections if connections is not None else [])

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        data = request.get_json()
        username = data.get("username")
        password = data.get("password")
        email = data.get("email")

        if not username or not password or not email:
            return jsonify({"error": "Missing fields"}), 400
        
        password_hash = hash_password(password)
        
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO Users (username, password_hash, email) VALUES (%s, %s, %s)",
                (username, password_hash, email)
            )
            conn.commit()
            return jsonify({"message": "Signup successful"})
        except Exception as e:
            conn.rollback()
            return jsonify({"error": str(e)})
        finally:
            cursor.close()
            conn.close()
    
    
    return render_template("signup.html")

@app.route("/login", methods=["POST"])
def login():
    data = request.get_json() 
    username = data.get("username")
    password = data.get("password")
    if not username or not password:
        return jsonify({"error": "Missing fields"}), 400
    password_hash = hash_password(password)
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM Users WHERE username=%s AND password_hash=%s", (username, password_hash))
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    if user:
        return jsonify({"message": "Login successful", "user_id": user["user_id"]})
    else:
        return jsonify({"error": "Invalid credentials"}), 401   

@app.route("/upload_database", methods=["POST"])
def upload_database():
    conn, cursor = None, None
    user_id = request.form.get("user_id", "").strip()
    password = request.form.get("password", "").strip()
    password_hash = hash_password(password)

    if not user_id or not password:
        return jsonify({"error": "Missing user_id or password"}), 400

    user = execute_query(
        "SELECT * FROM Users WHERE user_id=%s AND password_hash=%s",
        (user_id, password_hash)
    )

    if not user:
        return jsonify({"error": "INVALID CREDENTIALS"}), 401

    try:
        connection_name = request.form.get("connection_name")
        db_host = request.form.get("DB_HOST")
        db_user = request.form.get("DB_USER")
        db_password = request.form.get("DB_PASSWORD")
        db_name = request.form.get("DB_NAME")
        print("Form Data:", request.form.to_dict())
        if None in (connection_name, db_host, db_user, db_password, db_name):
            return jsonify({"error": "Missing database connection parameters"}), 400

        # Encrypt values
        db_host_enc, db_user_enc, db_password_enc, db_name_enc = encrypt(
            db_host, db_user, db_password, db_name
        )

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO DatabaseCred
            (connection_name, user_id, db_host_encrypted, db_user_encrypted, db_password_encrypted, db_name_encrypted)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (connection_name, user_id, db_host_enc, db_user_enc, db_password_enc, db_name_enc)
        )

        conn.commit()
        return jsonify({"message": "Successful"})

    except Exception as e:
        if conn :
            conn.rollback()
        return jsonify({"error": str(e)})
    finally:
        if cursor: 
            cursor.close()
        if conn: 
            conn.close()

@app.route("/upload_csv", methods=["POST"])
def upload_csv():
    user_id = request.form.get("user_id", "").strip()
    password = request.form.get("password", "").strip()

    if not user_id or not password:
        return jsonify({"error": "Missing user_id or Password"}), 400

    password_hash = hash_password(password)
    user = execute_query(
        "SELECT * FROM Users WHERE user_id=%s AND password_hash=%s",
        (user_id, password_hash)
    )
    
    if 'file' not in request.files:
        return jsonify({"error": "No file uploaded"}), 400
    
    if user:
        try:
            file = request.files['file']
            filename = secure_filename(file.filename)
            table_name = f"user_{user_id}_{os.path.splitext(filename)[0]}"

            _, df = create_table_from_csv(file.stream, table_name)
            
            file.stream.seek(0) 

            file_url, _ = save_file(user_id, file)
            
            execute_query(
                "INSERT INTO UserFiles (user_id, file_name, table_name, table_schema, file_url) VALUES (%s, %s, %s, %s, %s)",
                (user_id, filename, table_name, ", ".join(df.columns), file_url)
            )
            
            return jsonify({
                "message": f"Table '{table_name}' created with {len(df)} rows and file saved.",
                "table_name": table_name,
                "row_count": len(df)
            })
        except Exception as e:
            return jsonify({"error": f"An error occurred during upload: {str(e)}"}), 500
    else:
        return jsonify({"error": "Invalid Credentials"}), 401

@app.route("/query_sql_table", methods=["POST"])
def query_sql_table():
    user_id = request.form.get("user_id")
    password = request.form.get("password")
    table_name = request.form.get("table_name")
    english_query = request.form.get("english_query")
    
    if not user_id or not password or not table_name or not english_query:
        return jsonify({"error": "Missing fields"}), 400
    
    password_hash = hash_password(password)
    user = execute_query(
        "SELECT * FROM Users WHERE user_id=%s AND password_hash=%s", 
        (user_id, password_hash)
    )
    if user:
        try:
            schema_result = execute_query(f"DESCRIBE `{table_name}`")
            
            if schema_result is None:
                return jsonify({"error": f"Could not find or access the table named '{table_name}'."}), 404

            table_schema = ", ".join([f"`{col['Field']}` {col['Type']}" for col in schema_result])
            
            raw_sql = generate_sql(table_schema, english_query, f"`{table_name}`")
            sql_query = clean_sql(raw_sql)
            result = execute_query(sql_query)
            
            if result is None and not sql_query.strip().upper().startswith(("INSERT", "UPDATE", "DELETE")):
                 return jsonify({"error": "The generated SQL query failed to execute or returned no data. Please try rephrasing your question."}), 500

            return jsonify({"sql_query": sql_query, "result": result})
        except Exception as e:
            return jsonify({"error": f"An unexpected error occurred: {str(e)}"}), 500
    else: 
        return jsonify({"error" : "Invalid Credentials"}), 401

@app.route("/query_sql_database", methods=["POST"])
def query_sql_database():
    user_id = request.form.get("user_id")
    password = request.form.get("password")
    english_query = request.form.get("english_query")
    
    if not user_id or not password or not english_query:
        return jsonify({"error": "Missing fields"}), 400
    
    password_hash = hash_password(password)
    user = execute_query(
        "SELECT * FROM Users WHERE user_id=%s AND password_hash=%s", 
        (user_id, password_hash)
    )

    if user:
        try:
            conn = get_connection()
            cursor = conn.cursor(buffered=True)
            cursor.execute("SELECT user_id, db_host_encrypted, db_user_encrypted, db_password_encrypted, db_name_encrypted FROM databasecred WHERE user_id = %s",[user_id])
            _,host,user,password,database = cursor.fetchone()
            if not host:
                return jsonify({"error" : "No Database Found"})
            cursor.close()
            conn.close()
            DB_HOST,DB_USER,DB_PASSWORD,DB_NAME = decrypt(host,user,password,database)
            schema = {}
            conn = mysql.connector.connect(
                host=DB_HOST,
                user=DB_USER,
                password=DB_PASSWORD,
                database=DB_NAME,
                ssl_disabled=False
            )
            cursor = conn.cursor(buffered=True,dictionary = True)
            cursor.execute("SHOW TABLES")
            tables = cursor.fetchall()
            for table in tables: 
                table = list(table.values())[0]
                cursor.execute(f"DESCRIBE `{table}`")
                result = cursor.fetchall()
                schema[table] = result
            raw_sql = generate_sql(schema, english_query, "N.A.")
            sql_query = clean_sql(raw_sql)
            result = execute_query(sql_query)
            
            if result is None and not sql_query.strip().upper().startswith(("INSERT", "UPDATE", "DELETE")):
                 return jsonify({"error": "The generated SQL query failed to execute or returned no data. Please try rephrasing your question."}), 500

            return jsonify({"sql_query": sql_query, "result": result})
        except Exception as e:
            return jsonify({"error": f"An unexpected error occurred: {str(e)}"}), 500
        finally :
            cursor.close()
            conn.close()
    else: 
        return jsonify({"error" : "Invalid Credentials"}), 401


@app.route("/api/demo-query", methods=["POST"])
def demo_query():
    """Handles Text-to-SQL requests from the public landing page."""
    data = request.get_json()
    english_query = data.get("query")

    if not english_query:
        return jsonify({"error": "No query provided"}), 400

    conn = None
    cursor = None
    try:
        # Connect to the demo database using credentials from .env file
        conn = mysql.connector.connect(
            host=os.getenv("DEMO_DB_HOST"),
            user=os.getenv("DEMO_DB_USER"),
            password=os.getenv("DEMO_DB_PASSWORD"),
            database=os.getenv("DEMO_DB_NAME")
        )
        cursor = conn.cursor(dictionary=True)

        # Dynamically build the schema from the database
        schema = {}
        cursor.execute("SHOW TABLES")
        tables = cursor.fetchall()
        for table_row in tables:
            table_name = list(table_row.values())[0]
            cursor.execute(f"DESCRIBE `{table_name}`")
            columns = cursor.fetchall()
            schema[table_name] = columns

        # Generate the SQL query based on the fetched schema
        raw_sql = generate_sql(schema, english_query, "N.A.")
        sql_query = clean_sql(raw_sql)

        # Execute the generated query
        cursor.execute(sql_query)
        results = cursor.fetchall()

        # Convert decimal types to strings for JSON serialization
        for row in results:
            for key, value in row.items():
                if isinstance(value, decimal.Decimal):
                    row[key] = str(value)

        return jsonify({"sql": sql_query, "results": results})

    except Exception as e:
        print(f"Error in demo_query: {e}")
        return jsonify({"error": "Could not process the query."}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()



if __name__ == "__main__":  
    app.run(debug=True)