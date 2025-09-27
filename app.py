# app.py
from flask import Flask, request, jsonify,render_template
from werkzeug.utils import secure_filename
import os
import hashlib
from db import get_connection, execute_query
from utils.create_table_f_csv import create_table_from_csv
from query_generator import generate_sql  
from azure.storage.blob import BlobServiceClient
from cryptography.fernet import Fernet

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'user_uploads'

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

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

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def save_file(user_id, file):
    """
    Uploads a file to Azure Blob Storage and returns its URL and filename.
    """
    try:
        connection_string = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
        if not connection_string:
            raise ValueError("Error")
        blob_service_client = BlobServiceClient.from_connection_string(connection_string)
        container_name = "csv-uploads"
        filename = secure_filename(file.filename)
        blob_name = f"user_{user_id}/{filename}"
        blob_client = blob_service_client.get_blob_client(container=container_name, blob=blob_name)
        blob_client.upload_blob(file.stream, overwrite=True)
        
        return blob_client.url, filename
    except Exception as e:
        print(f"Error during file upload: {e}")
        raise

# --- Routes ---

@app.route("/")
def index():
    """Serves the login/signup page."""
    return render_template("index.html")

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
@app.route("/upload_database",methods = ["POST"])
def upload_database():
    return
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

            # 1. Create the database table first from the in-memory stream
            _, df = create_table_from_csv(file.stream, table_name)
            
            # 2. IMPORTANT: Rewind the stream so it can be read again for the upload
            file.stream.seek(0) 

            # 3. Now, save the file to Azure Blob Storage for safekeeping
            file_url, _ = save_file(user_id, file)
            
            # 4. Record the file metadata, including the Azure URL
            # Note: Ensure your UserFiles table has a 'file_url' TEXT column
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

@app.route("/query_sql", methods=["POST"])
def query_sql():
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

if __name__ == "__main__":  
    app.run(debug=True)