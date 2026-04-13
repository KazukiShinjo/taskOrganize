"""Main CLI entry point for task-organize"""

import sys
import click
from pathlib import Path

from dotenv import load_dotenv
from pathlib import Path

# .envのパスを明示
env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

from src.config import load_config
from src.logger import setup_logger, get_logger
from src.clients.google_drive_client import GoogleDriveClient
from src.clients.notion_client import NotionClient
from src.sync_engine import SyncEngine

logger = get_logger(__name__)


@click.command()
@click.option(
    '-d', '--drive-folder-id',
    type=str,
    help='Google Drive folder ID to sync from'
)
@click.option(
    '-n', '--notion-database-id',
    type=str,
    help='Notion database ID to sync to'
)
@click.option(
    '-c', '--config',
    type=click.Path(exists=True),
    help='Path to YAML configuration file'
)
@click.option(
    '--dry-run',
    is_flag=True,
    help='Preview changes without updating Notion database'
)
@click.option(
    '-v', '--verbose',
    is_flag=True,
    help='Enable verbose logging output'
)
def cli(drive_folder_id, notion_database_id, config, dry_run, verbose):
    """
    Sync Google Drive folder metadata to Notion database.
    
    \b
    Examples:
      task-organize -d FOLDER_ID -n DATABASE_ID
      task-organize --config config.yaml --verbose
      task-organize -d FOLDER_ID -n DATABASE_ID --dry-run
    """
    try:
        # Setup logging first
        setup_logger(verbose=verbose)
        logger.info(f"Task Organize v0.1.0 - Starting...")
        
        # Load configuration
        logger.debug("Loading configuration...")
        config_obj = load_config(
            config_file=config,
            drive_folder_id=drive_folder_id,
            notion_database_id=notion_database_id,
            verbose=verbose,
            dry_run=dry_run
        )
        
        # Validate configuration
        is_valid, errors = config_obj.validate()
        if not is_valid:
            logger.error("Configuration validation failed:")
            for error in errors:
                logger.error(f"  - {error}")
            sys.exit(1)
        
        logger.debug(f"Configuration: {config_obj.to_dict()}")
        
        # Initialize clients
        logger.debug("Initializing API clients...")
        
        gd_client = GoogleDriveClient(
            credentials_path=config_obj.google_drive["credentials_path"]
        )
        
        notion_client = NotionClient(
            api_token=config_obj.notion["api_token"],
            max_retries=config_obj.sync.get("max_retries", 5),
            retry_delay=config_obj.sync.get("retry_delay", 1)
        )
        
        # Create sync engine
        sync_engine = SyncEngine(gd_client, notion_client)
        
        # Perform synchronization
        stats = sync_engine.sync(
            drive_folder_id=config_obj.google_drive["folder_id"],
            database_id=config_obj.notion["database_id"],
            dry_run=dry_run
        )
        
        # Print summary
        logger.info(stats)
        
        # Exit with appropriate code
        if stats.errors:
            logger.warning(f"Sync completed with {len(stats.errors)} error(s)")
            sys.exit(1)
        else:
            logger.info("✓ Sync completed successfully")
            sys.exit(0)
    
    except KeyboardInterrupt:
        logger.warning("\nSync interrupted by user")
        sys.exit(130)
    except Exception as e:
        logger.error(f"Unrecoverable error: {e}")
        if verbose:
            import traceback
            logger.error(traceback.format_exc())
        sys.exit(1)


if __name__ == '__main__':
    cli()
