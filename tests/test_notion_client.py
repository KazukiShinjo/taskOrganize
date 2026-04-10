"""Tests for Notion client"""

from unittest.mock import Mock, patch, MagicMock
import requests
from src.clients.notion_client import NotionClient


def test_notion_client_init():
    """Test Notion client initialization"""
    client = NotionClient(api_token="test_token_123")
    
    assert client.api_token == "test_token_123"
    assert client.max_retries == 5
    assert client.retry_delay == 1.0
    assert "Bearer test_token_123" in client.headers["Authorization"]


def test_notion_client_map_file_to_properties():
    """Test mapping Google Drive file to Notion properties"""
    client = NotionClient(api_token="test_token")
    
    file_data = {
        'id': 'file_123',
        'name': 'Test Document.pdf',
        'created_at': '2024-01-01T10:00:00Z',
        'modified_at': '2024-01-02T15:30:00Z',
        'mime_type': 'application/pdf',
        'size': '1024000',
        'web_view_link': 'https://drive.google.com/file/d/file_123'
    }
    
    properties = client.map_file_to_notion_properties(file_data)
    
    # Check File Name
    assert properties['File Name']['title'][0]['text']['content'] == 'Test Document.pdf'
    
    # Check Google Drive File ID
    assert properties['Google Drive File ID']['rich_text'][0]['text']['content'] == 'file_123'
    
    # Check File Link
    assert properties['File Link']['url'] == 'https://drive.google.com/file/d/file_123'
    
    # Check dates
    assert properties['Created Date']['date']['start'] == '2024-01-01'
    assert properties['Modified Date']['date']['start'] == '2024-01-02'
    
    # Check numeric properties
    assert properties['File Size']['number'] == 1024000
    assert properties['MIME Type']['rich_text'][0]['text']['content'] == 'application/pdf'


def test_notion_client_map_file_minimal():
    """Test mapping file with minimal data"""
    client = NotionClient(api_token="test_token")
    
    file_data = {
        'id': 'file_456',
        'name': 'Simple File'
    }
    
    properties = client.map_file_to_notion_properties(file_data)
    
    assert properties['File Name']['title'][0]['text']['content'] == 'Simple File'
    assert properties['Google Drive File ID']['rich_text'][0]['text']['content'] == 'file_456'
    assert 'File Link' in properties


def test_notion_client_find_page_by_property():
    """Test finding page by property"""
    client = NotionClient(api_token="test_token")
    client.query_database = Mock(return_value=[{'id': 'page_123', 'properties': {}}])
    
    result = client.find_page_by_property("db_123", "Google Drive File ID", "file_123")
    
    assert result is not None
    assert result['id'] == 'page_123'
    client.query_database.assert_called_once()


def test_notion_client_find_page_not_found():
    """Test finding page when it doesn't exist"""
    client = NotionClient(api_token="test_token")
    client.query_database = Mock(return_value=[])
    
    result = client.find_page_by_property("db_123", "Google Drive File ID", "file_123")
    
    assert result is None


@patch('src.clients.notion_client.requests.request')
def test_notion_client_create_page(mock_request):
    """Test creating a new page"""
    mock_response = Mock()
    mock_response.json.return_value = {'id': 'page_789'}
    mock_request.return_value = mock_response
    
    client = NotionClient(api_token="test_token")
    properties = {'File Name': {'title': [{'text': {'content': 'Test'}}]}}
    
    result = client.create_page("db_123", properties)
    
    assert result['id'] == 'page_789'
    mock_request.assert_called_once()


@patch('src.clients.notion_client.requests.request')
def test_notion_client_update_page(mock_request):
    """Test updating an existing page"""
    mock_response = Mock()
    mock_response.json.return_value = {'id': 'page_789'}
    mock_request.return_value = mock_response
    
    client = NotionClient(api_token="test_token")
    properties = {'File Name': {'title': [{'text': {'content': 'Updated'}}]}}
    
    result = client.update_page("page_789", properties)
    
    assert result['id'] == 'page_789'
    mock_request.assert_called_once()


@patch('src.clients.notion_client.requests.request')
def test_notion_client_retry_logic(mock_request):
    """Test retry logic on API errors"""
    mock_response = Mock()
    mock_response.json.return_value = {'results': []}
    
    # Fail twice, then succeed
    mock_request.side_effect = [
        requests.exceptions.ConnectionError(),
        requests.exceptions.ConnectionError(),
        mock_response
    ]
    
    client = NotionClient(api_token="test_token", retry_delay=0.1)
    
    # Should succeed after retries
    result = client.query_database("db_123")
    
    assert result == []
    assert mock_request.call_count == 3
