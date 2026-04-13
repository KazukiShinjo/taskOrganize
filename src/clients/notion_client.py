"""Notion API client for database operations"""

import time
import requests
from typing import List, Dict, Optional, Any
from datetime import datetime

from src.logger import get_logger

logger = get_logger(__name__)

NOTION_API_VERSION = "2022-06-28"
NOTION_API_BASE_URL = "https://api.notion.com/v1"


class NotionClient:
    """Client for interacting with Notion API"""
    
    def __init__(self, api_token: str, max_retries: int = 5, retry_delay: float = 1.0):
        """
        Initialize Notion client
        
        Args:
            api_token: Notion API token (Bearer token)
            max_retries: Maximum number of retries for API requests
            retry_delay: Initial retry delay in seconds (uses exponential backoff)
        """
        self.api_token = api_token
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.headers = {
            "Authorization": f"Bearer {api_token}",
            "Notion-Version": NOTION_API_VERSION,
            "Content-Type": "application/json"
        }
    
    def _retry_request(self, method: str, url: str, **kwargs) -> requests.Response:
        """
        Execute HTTP request with exponential backoff retry logic
        
        Args:
            method: HTTP method (GET, POST, PATCH, etc.)
            url: Request URL
            **kwargs: Additional arguments to pass to requests
        
        Returns:
            Response object
        
        Raises:
            requests.RequestException: If request fails after all retries
        """
        attempt = 0
        last_exception = None
        
        while attempt < self.max_retries:
            try:
                response = requests.request(
                    method, url, headers=self.headers, **kwargs, timeout=30
                )
                response.raise_for_status()
                return response
            
            except requests.exceptions.RequestException as e:
                last_exception = e
                attempt += 1
                
                # Check if it's a rate limit error
                if hasattr(e, 'response') and e.response and e.response.status_code == 429:
                    # Get retry-after header if available
                    retry_after = e.response.headers.get('Retry-After', None)
                    wait_time = int(retry_after) if retry_after else self.retry_delay * (2 ** (attempt - 1))
                    
                    if attempt < self.max_retries:
                        logger.warning(f"Rate limited. Retrying in {wait_time}s (attempt {attempt}/{self.max_retries})...")
                        time.sleep(wait_time)
                    else:
                        logger.error(f"Rate limited. Max retries exceeded.")
                        raise
                
                # For other errors
                elif attempt >= self.max_retries:
                    logger.error(f"Request failed after {self.max_retries} retries: {e}")
                    raise
                else:
                    wait_time = self.retry_delay * (2 ** (attempt - 1))
                    logger.warning(f"Request failed (attempt {attempt}/{self.max_retries}): {e}. Retrying in {wait_time}s...")
                    time.sleep(wait_time)
        
        raise last_exception
    
    def query_database(self, database_id: str, filter_property: Optional[Dict] = None) -> List[Dict[str, Any]]:
        """
        Query Notion database
        
        Args:
            database_id: Notion database ID
            filter_property: Optional filter object for database query
        
        Returns:
            List of page objects from database
        """
        logger.debug(f"Querying Notion database: {database_id}")
        
        url = f"{NOTION_API_BASE_URL}/databases/{database_id}/query"
        
        payload = {}
        if filter_property:
            payload["filter"] = filter_property
        
        pages = []
        start_cursor = None
        
        try:
            while True:
                if start_cursor:
                    payload["start_cursor"] = start_cursor
                
                response = self._retry_request("POST", url, json=payload)
                data = response.json()
                
                pages.extend(data.get('results', []))
                
                if not data.get('has_more'):
                    break
                
                start_cursor = data.get('next_cursor')
            
            logger.debug(f"Found {len(pages)} pages in database")
            return pages
        
        except Exception as e:
            logger.error(f"Error querying Notion database: {e}")
            raise
    
    def find_page_by_property(self, database_id: str, property_name: str, value: str) -> Optional[Dict[str, Any]]:
        """
        Find a page in database by property value
        
        Args:
            database_id: Notion database ID
            property_name: Name of the property to search
            value: Value to match
        
        Returns:
            Page object if found, None otherwise
        """
        logger.debug(f"Searching for page with {property_name}={value}")
        
        filter_obj = {
            "property": property_name,
            "rich_text": {
                "equals": value
            }
        }
        
        pages = self.query_database(database_id, filter_obj)
        
        if pages:
            logger.debug(f"Found existing page for {property_name}={value}")
            return pages[0]
        
        return None
    
    def create_page(self, database_id: str, properties: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a new page in database
        
        Args:
            database_id: Notion database ID
            properties: Page properties dictionary
        
        Returns:
            Created page object
        """
        logger.debug(f"Creating new page in database {database_id}")
        
        url = f"{NOTION_API_BASE_URL}/pages"
        
        payload = {
            "parent": {
                "type": "database_id",
                "database_id": database_id
            },
            "properties": properties
        }
        
        try:
            response = self._retry_request("POST", url, json=payload)
            page = response.json()
            logger.info(f"Created new page: {page.get('id')}")
            return page
        
        except Exception as e:
            logger.error(f"Error creating page in Notion: {e}")
            raise
    
    def update_page(self, page_id: str, properties: Dict[str, Any]) -> Dict[str, Any]:
        """
        Update an existing page
        
        Args:
            page_id: Notion page ID
            properties: Page properties to update
        
        Returns:
            Updated page object
        """
        logger.debug(f"Updating page {page_id}")
        
        url = f"{NOTION_API_BASE_URL}/pages/{page_id}"
        
        payload = {
            "properties": properties
        }
        
        try:
            response = self._retry_request("PATCH", url, json=payload)
            page = response.json()
            logger.info(f"Updated page: {page_id}")
            return page
        
        except Exception as e:
            logger.error(f"Error updating page {page_id}: {e}")
            raise
    
    def map_file_to_notion_properties(self, file_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Map Google Drive file metadata to Notion page properties
        
        Args:
            file_data: File metadata from Google Drive
        
        Returns:
            Notion page properties dictionary
        """
        properties = {
            "File Name": {
                "title": [
                    {
                        "text": {
                            "content": file_data.get('name', 'Unknown')
                        }
                    }
                ]
            },
            "Google Drive File ID": {
                "rich_text": [
                    {
                        "text": {
                            "content": file_data.get('id', '')
                        }
                    }
                ]
            },
            "File Link": {
                "url": file_data.get('web_view_link') or ""
            }
        }
        
        # Add optional date properties
        if file_data.get('created_at'):
            properties["Created Date"] = {
                "date": {
                    "start": file_data['created_at'].split('T')[0]
                }
            }
        
        if file_data.get('modified_at'):
            properties["Modified Date"] = {
                "date": {
                    "start": file_data['modified_at'].split('T')[0]
                }
            }
        
        # Add optional numeric properties
        if file_data.get('size'):
            properties["File Size"] = {
                "number": int(file_data['size'])
            }
        
        # Add MIME type
        if file_data.get('mime_type'):
            properties["MIME Type"] = {
                "rich_text": [
                    {
                        "text": {
                            "content": file_data['mime_type']
                        }
                    }
                ]
            }
        
        return properties
    
    def get_database_schema(self, database_id: str) -> Dict[str, Any]:
        """
        Get schema information of a Notion database
        
        Args:
            database_id: Notion database ID
        
        Returns:
            Database schema information
        """
        logger.debug(f"Fetching schema for database {database_id}")
        
        url = f"{NOTION_API_BASE_URL}/databases/{database_id}"
        
        try:
            response = self._retry_request("GET", url)
            database = response.json()
            logger.debug(f"Database schema retrieved: {len(database.get('properties', {}))} properties")
            return database
        
        except Exception as e:
            logger.error(f"Error getting database schema: {e}")
            raise
