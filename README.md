# Task Organize - Google Drive to Notion Sync CLI

A Python CLI tool that syncs file metadata from a Google Drive folder to a Notion database. Perfect for organizing and tracking files across platforms.

## Features

- 📁 **Google Drive Integration**: Fetch file metadata from any Google Drive folder using OAuth 2.0
- 💾 **Notion Sync**: Automatically create or update records in a Notion database
- 🔄 **Smart Updates**: Only creates new records or updates existing ones based on file IDs
- 📋 **Metadata Sync**: Transfers file name, ID, creation date, modification date, and sharing link
- 🏃 **Dry-Run Mode**: Preview changes before applying them (`--dry-run`)
- 🔇 **Verbose Logging**: Track detailed execution flow with `--verbose`
- 🛡️ **Error Handling**: Robust retry logic for API rate limits and transient errors
- ⚙️ **Flexible Configuration**: Load settings from environment variables, config files, or CLI arguments

## Requirements

- Python 3.10 or higher
- Google Drive API credentials (OAuth 2.0)
- Notion API token
- Notion database with appropriate schema

## Installation

### 1. Clone the repository
```bash
git clone https://github.com/yourusername/task-organize.git
cd task-organize
```

### 2. Create a virtual environment
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Install the package
```bash
pip install -e .
```

## Setup & Authentication

### Google Drive API Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project
3. Enable the Google Drive API
4. Create OAuth 2.0 credentials (Desktop application)
5. Download the credentials JSON file
6. Place it as `credentials.json` in the project root, or specify the path via `--google-credentials-path`

### Notion API Setup

1. Create a new integration at [Notion Developers](https://developers.notion.com/)
2. Copy your Notion API token
3. Share your Notion database with the integration
4. Get the database ID (visible in the database URL)

## Configuration

### Option 1: Environment Variables
```bash
export GOOGLE_DRIVE_FOLDER_ID="your_folder_id"
export NOTION_DATABASE_ID="your_database_id"
export NOTION_API_TOKEN="your_notion_token"
export GOOGLE_CREDENTIALS_PATH="path/to/credentials.json"
```

### Option 2: Config File (YAML)
Create a `config.yaml` file:
```yaml
google_drive:
  folder_id: "your_folder_id"
  credentials_path: "path/to/credentials.json"

notion:
  database_id: "your_database_id"
  api_token: "your_notion_token"

sync:
  verbose: false
  dry_run: false
```

### Option 3: CLI Arguments
```bash
task-organize --drive-folder-id "ID" --notion-database-id "ID" --config config.yaml --verbose
```

## Usage

### Basic Sync
```bash
task-organize --drive-folder-id "YOUR_FOLDER_ID" --notion-database-id "YOUR_DB_ID"
```

### With Config File
```bash
task-organize --config config.yaml
```

### Dry-Run (Preview Changes)
```bash
task-organize --drive-folder-id "ID" --notion-database-id "ID" --dry-run
```

### Verbose Output
```bash
task-organize --drive-folder-id "ID" --notion-database-id "ID" --verbose
```

### All Options
```bash
task-organize \
  --drive-folder-id "your_folder_id" \
  --notion-database-id "your_database_id" \
  --config config.yaml \
  --verbose \
  --dry-run
```

## Notion Database Schema

Create a Notion database with the following properties:

| Property Name | Type | Description |
|---------------|------|-------------|
| File Name | Text | Name of the file from Google Drive |
| Google Drive File ID | Text | Unique Google Drive file ID (used for matching) |
| Created Date | Date | File creation date |
| Modified Date | Date | File last modification date |
| File Link | URL | Link to the file in Google Drive |
| File Size | Number | File size in bytes |
| MIME Type | Text | File MIME type (e.g., application/pdf) |

## CLI Options

- `-d, --drive-folder-id TEXT`: Google Drive folder ID to sync (required unless in config)
- `-n, --notion-database-id TEXT`: Notion database ID to sync to (required unless in config)
- `-c, --config FILE`: Path to YAML configuration file
- `--dry-run`: Preview changes without updating Notion database
- `-v, --verbose`: Enable verbose logging output
- `--help`: Show help message

## Output Example

```
Starting sync...
Fetching files from Google Drive folder: 1a2b3c4d5e6f...
Found 5 files in Google Drive
Querying Notion database: 9z8y7x6w5v4u...
Found 2 existing records in Notion

Operations planned:
  Created: 3 new records
  Updated: 2 existing records
  Skipped: 0 records

Sync completed successfully!
```

## Error Handling

- **API Rate Limits**: Implements exponential backoff retry logic (up to 5 attempts)
- **Authentication Errors**: Clear error messages guide you to fix credentials
- **Validation Errors**: Comprehensive checks for required parameters and database schema
- **Network Errors**: Automatic retries for transient failures

## Development

### Running Tests
```bash
pytest tests/
```

### Running Specific Tests
```bash
pytest tests/test_config.py -v
pytest tests/test_google_drive_client.py -v
```

## Troubleshooting

### "Credentials not found"
- Ensure `credentials.json` exists in the project root or specify `--google-credentials-path`
- Check that the path is correct and the file is readable

### "Notion API token invalid"
- Verify the token is correct
- Ensure the integration has access to the database (share database with integration)

### "Database schema mismatch"
- Check that all required properties exist in your Notion database
- Ensure property names exactly match the schema definition

### Rate Limiting
- The tool automatically retries with exponential backoff
- Consider reducing the number of files or splitting into multiple folders

## License

MIT License - see LICENSE file for details

## Contributing

Contributions are welcome! Please follow these steps:
1. Fork the repository
2. Create a feature branch (`git checkout -b feature/your-feature`)
3. Commit your changes (`git commit -am 'Add new feature'`)
4. Push to the branch (`git push origin feature/your-feature`)
5. Open a Pull Request

## Support

For issues, questions, or suggestions, please open an issue on GitHub.
