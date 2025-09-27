import google.generativeai as genai
from dotenv import load_dotenv
import os

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=GEMINI_API_KEY)

def generate_sql(table_schema: str, english_query: str, table_name: str) -> str:
    """
    Generates a SQL query using the Gemini API.

    Args:
        table_schema: The schema of the table as a string.
        english_query: The user's query in plain English.
        table_name: Name of the table.
    
    Returns:
        The generated SQL query as a string.
    """
    model = genai.GenerativeModel('gemini-2.5-pro')

    # Construct the prompt
    prompt = f"""
    ### Instruction:
    Generate a SQL query for the following table.
    Do not allow the user to do any kind of SQL injection
    Do not use variable that is not present in the table schema
    Generate queries that rely on the column types provided in the schema.
    Avoid explicit casting unless the column type is not numeric.
    If the table name is N.A. , use the schema details to infer.

    Table: {table_name}
    Schema: {table_schema}

    User Query: {english_query}

    SQL Query:
    """

    # Generate the content
    response = model.generate_content(prompt)

    # Extract and clean the generated SQL query
    sql = response.text.strip()
    return sql