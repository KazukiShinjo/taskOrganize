"""Google Drive API client with OAuth 2.0 authentication"""

import os
import pickle
import time
from pathlib import Path
from typing import List, Dict, Optional, Any
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.api_core.exceptions import GoogleAPICallError
from googleapiclient.discovery import build

from src.logger import get_logger

logger = get_logger(__name__)

# Scopes required for Google Drive API
SCOPES = ['https://www.googleapis.com/auth/drive.readonly']


class GoogleDriveClient:
    """Client for interacting with Google Drive API"""
    
    def __init__(self, credentials_path: str = "credentials.json", token_path: str = "token.pickle"):
        """
        Initialize Google Drive client
        
        Args:
            credentials_path: Path to Google OAuth credentials JSON file
            token_path: Path to store/retrieve OAuth token
        """
        self.credentials_path = Path(credentials_path)
        self.token_path = Path(token_path)
        self.service = None
        self.creds = None
        self.max_retries = 5
        self.retry_delay = 1
    
    def _authenticate(self) -> None:
        """Authenticate with Google Drive API using OAuth 2.0"""
        logger.debug("Starting Google Drive authentication...")
        
        # Try to load existing token
        if self.token_path.exists():
            logger.debug(f"Loading existing token from {self.token_path}")
            with open(self.token_path, 'rb') as token_file:
                self.creds = pickle.load(token_file)
        
        # Refresh or create new token
        if self.creds and self.creds.expired and self.creds.refresh_token:
            logger.debug("Refreshing expired credentials...")
            self.creds.refresh(Request())
        elif not self.creds or not self.creds.valid:
            logger.debug("Creating new OAuth 2.0 flow...")
            flow = InstalledAppFlow.from_client_secrets_file(
                self.credentials_path, SCOPES
            )
            self.creds = flow.run_local_server(port=0)
            
            # Save token for future use
            with open(self.token_path, 'wb') as token_file:
                pickle.dump(self.creds, token_file)
            logger.debug(f"Token saved to {self.token_path}")
        
        # Build service
        self.service = build('drive', 'v3', credentials=self.creds)
        logger.info("Successfully authenticated with Google Drive API")
    
    def _retry_operation(self, operation, *args, **kwargs) -> Any:
        """
        Execute operation with exponential backoff retry logic
        
        Args:
            operation: Callable to execute
            *args: Positional arguments
            **kwargs: Keyword arguments
        
        Returns:
            Result of operation
        
        Raises:
            Exception: If operation fails after all retries
        """
        attempt = 0
        last_exception = None
        
        while attempt < self.max_retries:
            try:
                return operation(*args, **kwargs)
            except GoogleAPICallError as e:
                last_exception = e
                attempt += 1
                
                if attempt >= self.max_retries:
                    logger.error(f"Operation failed after {self.max_retries} retries: {e}")
                    raise
                
                # Exponential backoff
                wait_time = self.retry_delay * (2 ** (attempt - 1))
                logger.warning(f"API error (attempt {attempt}/{self.max_retries}): {e}. Retrying in {wait_time}s...")
                time.sleep(wait_time)
            except Exception as e:
                logger.error(f"Unexpected error in operation: {e}")
                raise
    
    def list_files(self, folder_id: str) -> List[Dict[str, Any]]:
        """
        List all files in a Google Drive folder
        
        Args:
            folder_id: Google Drive folder ID
        
        Returns:
            List of file metadata dictionaries
        """
        if not self.service:
            self._authenticate()
        
        logger.info(f"Fetching files from Google Drive folder: {folder_id}")
        
        files = []
        page_token = None
        
        try:
            while True:
                def fetch_page():
                    return self.service.files().list(
                        q=f"'{folder_id}' in parents and trashed = false",
                        spaces='drive',
                        fields='nextPageToken, files(id, name, createdTime, modifiedTime, mimeType, size, webViewLink)',
                        pageSize=1000,
                        pageToken=page_token
                    ).execute()
                
                results = self._retry_operation(fetch_page)
                
                for file in results.get('files', []):
                    files.append({
                        'id': file.get('id'),
                        'name': file.get('name'),
                        'created_at': file.get('createdTime'),
                        'modified_at': file.get('modifiedTime'),
                        'mime_type': file.get('mimeType'),
                        'size': file.get('size'),
                        'web_view_link': file.get('webViewLink')
                    })
                
                page_token = results.get('nextPageToken')
                if not page_token:
                    break
            
            logger.info(f"Found {len(files)} files in Google Drive folder")
            return files
        
        except Exception as e:
            logger.error(f"Error listing files from Google Drive: {e}")
            raise
    
    def get_file_metadata(self, file_id: str) -> Dict[str, Any]:
        """
        Get metadata for a specific file
        
        Args:
            file_id: Google Drive file ID
        
        Returns:
            File metadata dictionary
        """
        if not self.service:
            self._authenticate()
        
        try:
            def fetch_file():
                return self.service.files().get(
                    fileId=file_id,
                    fields='id, name, createdTime, modifiedTime, mimeType, size, webViewLink'
                ).execute()
            
            file = self._retry_operation(fetch_file)
            
            return {
                'id': file.get('id'),
                'name': file.get('name'),
                'created_at': file.get('createdTime'),
                'modified_at': file.get('modifiedTime'),
                'mime_type': file.get('mimeType'),
                'size': file.get('size'),
                'web_view_link': file.get('webViewLink')
            }
        
        except Exception as e:
            logger.error(f"Error getting metadata for file {file_id}: {e}")
            raise
