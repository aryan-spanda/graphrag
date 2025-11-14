"""
Data source factory for creating appropriate data source instances.
"""

from typing import Dict, Any
import logging
from sources.base import BaseDataSource

logger = logging.getLogger(__name__)


class DataSourceFactory:
    """Factory for creating data source instances with lazy loading."""
    
    # Map of source types to their import paths (no actual imports yet)
    _source_map = {
        "filesystem": ("sources", "FileSystemSource"),
        "cmis": ("sources", "CmisSource"),
        "alfresco": ("sources", "AlfrescoSource"),
        "web": ("sources", "WebSource"),
        "wikipedia": ("sources", "WikipediaSource"),
        "youtube": ("sources", "YouTubeSource"),
        "s3": ("sources", "S3Source"),
        "gcs": ("sources", "GCSSource"),
        "azure_blob": ("sources", "AzureBlobSource"),
        "onedrive": ("sources", "OneDriveSource"),
        "sharepoint": ("sources", "SharePointSource"),
        "box": ("sources", "BoxSource"),
        "google_drive": ("sources", "GoogleDriveSource")
    }
    
    @classmethod
    def _get_source_class(cls, source_type: str):
        """Lazy import of a specific source class only when needed."""
        if source_type not in cls._source_map:
            return None
        
        module_name, class_name = cls._source_map[source_type]
        module = __import__(module_name, fromlist=[class_name])
        return getattr(module, class_name)
    
    @classmethod
    def create_source(cls, source_type: str, config: Dict[str, Any]) -> BaseDataSource:
        """
        Create a data source instance based on type and configuration.
        
        Args:
            source_type: Type of data source (e.g., "web", "s3", "gcs")
            config: Configuration dictionary for the data source
            
        Returns:
            BaseDataSource: Configured data source instance
            
        Raises:
            ValueError: If source type is not supported
            Exception: If source creation fails
        """
        if source_type not in cls._source_map:
            available_types = ", ".join(cls._source_map.keys())
            raise ValueError(f"Unsupported data source type: {source_type}. Available types: {available_types}")
        
        # Lazy import only the specific source we need
        source_class = cls._get_source_class(source_type)
        
        try:
            logger.info(f"Creating {source_type} data source")
            source = source_class(config)
            
            # Validate configuration
            if not source.validate_config():
                raise ValueError(f"Invalid configuration for {source_type} data source")
            
            logger.info(f"Successfully created {source_type} data source")
            return source
            
        except Exception as e:
            logger.error(f"Failed to create {source_type} data source: {str(e)}")
            raise
    
    @classmethod
    def get_supported_types(cls) -> list:
        """Get list of supported data source types."""
        return list(cls._source_map.keys())
    
    @classmethod
    def is_supported(cls, source_type: str) -> bool:
        """Check if a data source type is supported."""
        return source_type in cls._source_map
