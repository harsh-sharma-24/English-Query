from azure.storage.blob import BlobServiceClient
import os
from werkzeug.utils import secure_filename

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
