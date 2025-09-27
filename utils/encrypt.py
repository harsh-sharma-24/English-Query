from cryptography.fernet import Fernet
from dotenv import load_dotenv
import os

load_dotenv()
token = os.getenv("FERNET_KEY")
token = Fernet(token)

def encrypt(DB_HOST,DB_USER,DB_PASSWORD,DB_NAME):
    DB_HOST = token.encrypt(DB_HOST.encode())
    DB_USER = token.encrypt(DB_USER.encode())
    DB_PASSWORD = token.encrypt(DB_PASSWORD.encode())
    DB_NAME = token.encrypt(DB_NAME.encode())
    return DB_HOST,DB_USER,DB_PASSWORD,DB_NAME

def decrypt(host,user,password,database):
    host = token.decrypt(host).decode()
    user = token.decrypt(user).decode()
    password = token.decrypt(password).decode()
    database = token.decrypt(database).decode()
    return host,user,password,database
