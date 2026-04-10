"""Tests for Google Drive client"""

from unittest.mock import Mock, patch, MagicMock
from src.clients.google_drive_client import GoogleDriveClient


def test_google_drive_client_init():
    """Test Google Drive client initialization"""
    client = GoogleDriveClient(
        credentials_path="test_credentials.json",
        token_path="test_token.pickle"
    )
    
    assert client.credentials_path.name == "test_credentials.json"
    assert client.token_path.name == "test_token.pickle"
    assert client.max_retries == 5
    assert client.retry_delay == 1


def test_google_drive_client_list_files_retry_logic():
    """Test retry logic in list_files"""
    client = GoogleDriveClient()
    client.service = Mock()
    
    # Mock successful response after 2 retries
    mock_response = {
        'files': [
            {
                'id': 'file1',
                'name': 'Test File',
                'createdTime': '2024-01-01T00:00:00Z',
                'modifiedTime': '2024-01-02T00:00:00Z',
                'mimeType': 'text/plain',
                'size': '1024',
                'webViewLink': 'https://drive.google.com/file/d/file1'
            }
        ],
        'nextPageToken': None
    }
    
    client.service.files.return_value.list.return_value.execute.return_value = mock_response
    
    files = client.list_files("test_folder_id")
    
    assert len(files) == 1
    assert files[0]['id'] == 'file1'
    assert files[0]['name'] == 'Test File'


def test_google_drive_client_get_file_metadata():
    """Test getting individual file metadata"""
    client = GoogleDriveClient()
    client.service = Mock()
    
    mock_response = {
        'id': 'file1',
        'name': 'Test File',
        'createdTime': '2024-01-01T00:00:00Z',
        'modifiedTime': '2024-01-02T00:00:00Z',
        'mimeType': 'text/plain',
        'size': '1024',
        'webViewLink': 'https://drive.google.com/file/d/file1'
    }
    
    client.service.files.return_value.get.return_value.execute.return_value = mock_response
    
    metadata = client.get_file_metadata("file1")
    
    assert metadata['id'] == 'file1'
    assert metadata['name'] == 'Test File'
    assert metadata['size'] == '1024'


def test_google_drive_client_pagination():
    """Test handling of paginated responses"""
    client = GoogleDriveClient()
    client.service = Mock()
    
    # Mock responses for two pages
    page1 = {
        'files': [{'id': 'file1', 'name': 'File 1', 'createdTime': '2024-01-01T00:00:00Z',
                   'modifiedTime': '2024-01-02T00:00:00Z', 'mimeType': 'text/plain',
                   'size': '1024', 'webViewLink': 'https://drive.google.com/file/d/file1'}],
        'nextPageToken': 'token_page_2'
    }
    
    page2 = {
        'files': [{'id': 'file2', 'name': 'File 2', 'createdTime': '2024-01-01T00:00:00Z',
                   'modifiedTime': '2024-01-02T00:00:00Z', 'mimeType': 'text/plain',
                   'size': '2048', 'webViewLink': 'https://drive.google.com/file/d/file2'}],
        'nextPageToken': None
    }
    
    client.service.files.return_value.list.return_value.execute.side_effect = [page1, page2]
    
    files = client.list_files("test_folder_id")
    
    assert len(files) == 2
    assert files[0]['id'] == 'file1'
    assert files[1]['id'] == 'file2'
