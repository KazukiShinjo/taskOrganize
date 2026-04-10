"""Sync engine that orchestrates Google Drive to Notion synchronization"""

from typing import List, Dict, Any, Tuple
from src.clients.google_drive_client import GoogleDriveClient
from src.clients.notion_client import NotionClient
from src.logger import get_logger

logger = get_logger(__name__)


class SyncStats:
    """Statistics for sync operation"""
    
    def __init__(self):
        self.total_files = 0
        self.created_count = 0
        self.updated_count = 0
        self.skipped_count = 0
        self.errors = []
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert stats to dictionary"""
        return {
            "total_files": self.total_files,
            "created": self.created_count,
            "updated": self.updated_count,
            "skipped": self.skipped_count,
            "errors": len(self.errors)
        }
    
    def __str__(self) -> str:
        """String representation of stats"""
        return (
            f"\n{'='*50}\n"
            f"Sync Statistics:\n"
            f"  Total files processed: {self.total_files}\n"
            f"  Created: {self.created_count}\n"
            f"  Updated: {self.updated_count}\n"
            f"  Skipped: {self.skipped_count}\n"
            f"  Errors: {len(self.errors)}\n"
            f"{'='*50}\n"
        )


class SyncEngine:
    """Main synchronization engine"""
    
    def __init__(
        self,
        google_drive_client: GoogleDriveClient,
        notion_client: NotionClient
    ):
        """
        Initialize sync engine
        
        Args:
            google_drive_client: Google Drive API client
            notion_client: Notion API client
        """
        self.gd_client = google_drive_client
        self.notion_client = notion_client
    
    def sync(
        self,
        drive_folder_id: str,
        database_id: str,
        dry_run: bool = False
    ) -> SyncStats:
        """
        Synchronize files from Google Drive folder to Notion database
        
        Args:
            drive_folder_id: Google Drive folder ID to sync from
            database_id: Notion database ID to sync to
            dry_run: If True, preview changes without updating
        
        Returns:
            SyncStats object with operation statistics
        """
        stats = SyncStats()
        
        try:
            logger.info("=" * 50)
            logger.info("Starting synchronization...")
            logger.info("=" * 50)
            
            # Fetch files from Google Drive
            logger.info(f"Fetching files from Google Drive folder: {drive_folder_id}")
            files = self.gd_client.list_files(drive_folder_id)
            stats.total_files = len(files)
            logger.info(f"Found {len(files)} files in Google Drive")
            
            # Get database schema to validate
            logger.debug(f"Validating Notion database schema...")
            schema = self.notion_client.get_database_schema(database_id)
            required_properties = self._validate_schema(schema)
            
            if not required_properties["valid"]:
                logger.warning(f"Database schema warnings: {required_properties['warnings']}")
            
            # Process each file
            logger.info("Processing files...")
            for i, file in enumerate(files, 1):
                logger.debug(f"Processing file {i}/{len(files)}: {file.get('name')}")
                
                try:
                    self._process_file(
                        file, database_id, dry_run, stats
                    )
                except Exception as e:
                    error_msg = f"Error processing file {file.get('name')}: {e}"
                    logger.error(error_msg)
                    stats.errors.append(error_msg)
            
            logger.info("=" * 50)
            logger.info(f"Synchronization {'preview' if dry_run else 'completed'}!")
            logger.info(stats)
            
            return stats
        
        except Exception as e:
            logger.error(f"Fatal error during synchronization: {e}")
            stats.errors.append(f"Fatal error: {e}")
            raise
    
    def _validate_schema(self, database: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate that database has required properties
        
        Args:
            database: Database schema from Notion
        
        Returns:
            Dictionary with validation results
        """
        required_properties = [
            "File Name",
            "Google Drive File ID",
            "Created Date",
            "Modified Date",
            "File Link",
            "File Size",
            "MIME Type"
        ]
        
        existing_properties = set(database.get("properties", {}).keys())
        missing = [p for p in required_properties if p not in existing_properties]
        
        warnings = []
        if missing:
            warnings.append(f"Missing properties: {', '.join(missing)}")
        
        return {
            "valid": len(missing) == 0,
            "warnings": warnings,
            "existing": list(existing_properties)
        }
    
    def _process_file(
        self,
        file_data: Dict[str, Any],
        database_id: str,
        dry_run: bool,
        stats: SyncStats
    ) -> None:
        """
        Process a single file - create or update in Notion
        
        Args:
            file_data: File metadata from Google Drive
            database_id: Notion database ID
            dry_run: If True, don't make actual changes
            stats: Statistics object to update
        """
        file_id = file_data.get('id')
        file_name = file_data.get('name')
        
        logger.debug(f"Processing file: {file_name} (ID: {file_id})")
        
        # Check if page already exists in Notion
        existing_page = self.notion_client.find_page_by_property(
            database_id, "Google Drive File ID", file_id
        )
        
        # Map file to Notion properties
        notion_properties = self.notion_client.map_file_to_notion_properties(file_data)
        
        if existing_page:
            # Update existing page
            page_id = existing_page['id']
            logger.info(f"Updating existing page: {file_name}")
            
            if not dry_run:
                self.notion_client.update_page(page_id, notion_properties)
            else:
                logger.info(f"[DRY RUN] Would update page: {page_id}")
            
            stats.updated_count += 1
        
        else:
            # Create new page
            logger.info(f"Creating new page: {file_name}")
            
            if not dry_run:
                self.notion_client.create_page(database_id, notion_properties)
            else:
                logger.info(f"[DRY RUN] Would create new page for: {file_name}")
            
            stats.created_count += 1
