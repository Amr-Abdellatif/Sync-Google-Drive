import os
import io
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

# If modifying these scopes, delete the file token.json.
SCOPES = ['https://www.googleapis.com/auth/drive.file']

def authenticate_google_drive():
    """Shows user authentication flow and returns the service object."""
    creds = None
    # The file token.json stores the user's access and refresh tokens, and is
    # created automatically when the authorization flow completes for the first time.
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    # If there are no (valid) credentials available, let the user log in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            # Assumes you have credentials.json downloaded from the Google Cloud Console
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        # Save the credentials for the next run
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
    
    # Build the service object
    return build('drive', 'v3', credentials=creds)

def create_folder(service, name, parent_id=None):
    """Create a folder on Google Drive and returns its ID."""
    file_metadata = {
        'name': name,
        'mimeType': 'application/vnd.google-apps.folder'
    }
    if parent_id:
        file_metadata['parents'] = [parent_id]
        
    file = service.files().create(body=file_metadata, fields='id').execute()
    print(f'Folder created: "{name}" (ID: {file.get("id")})')
    return file.get('id')

def upload_file(service, filepath, parent_id):
    """Upload a file to the specified Google Drive folder."""
    filename = os.path.basename(filepath)
    print(f'   -> Uploading file: "{filename}"')
    
    file_metadata = {
        'name': filename,
        'parents': [parent_id]
    }
    
    # The MediaFileUpload handles determining the correct MIME type
    media = MediaFileUpload(filepath, resumable=True)
    
    file = service.files().create(body=file_metadata, media_body=media, fields='id').execute()
    # print(f'- Uploaded file ID: {file.get("id")}') # Optional: log file IDs

def upload_folder_contents(service, local_folder_path, parent_folder_id):
    """Recursively traverses and uploads contents of a local folder."""
    
    for item in os.listdir(local_folder_path):
        local_path = os.path.join(local_folder_path, item)
        
        if os.path.isdir(local_path):
            # 1. Create the corresponding subfolder on Google Drive
            subfolder_id = create_folder(service, item, parent_id=parent_folder_id)
            
            # 2. Recursively upload contents of the local subfolder
            upload_folder_contents(service, local_path, subfolder_id)
            
        elif os.path.isfile(local_path):
            # Upload the file
            upload_file(service, local_path, parent_folder_id)
            
def main(local_folder_to_upload):
    """Main function to run the upload process."""
    if not os.path.isdir(local_folder_to_upload):
        print(f"Error: The folder '{local_folder_to_upload}' does not exist.")
        return

    # 1. Authenticate and get the Drive service object
    print("Starting Google Drive authentication...")
    service = authenticate_google_drive()
    print("Authentication successful.")

    # Get the name of the folder we are uploading
    folder_name = os.path.basename(os.path.normpath(local_folder_to_upload))
    
    # 2. Create the root folder on Google Drive
    print(f"\nCreating root folder '{folder_name}' on Google Drive...")
    gdrive_root_folder_id = create_folder(service, folder_name)
    
    # 3. Upload all contents recursively
    print(f"\nStarting recursive upload of contents from '{local_folder_to_upload}'...")
    upload_folder_contents(service, local_folder_to_upload, gdrive_root_folder_id)
    
    print("\n✅ Upload process complete!")


# --- Configuration ---
# Set the path to the local folder you want to upload
# IMPORTANT: Use an absolute path or ensure the relative path is correct
LOCAL_FOLDER_PATH = './data'

if __name__ == '__main__':
    main(LOCAL_FOLDER_PATH)