"""
Data source modules for Flexible GraphRAG.

This package contains modular data source implementations using LlamaIndex Hub readers.
Each data source is implemented as a separate module for better maintainability.

Lazy loading is used to avoid importing unnecessary dependencies.
"""

# Only export the names - actual imports happen when accessed
__all__ = [
    "BaseDataSource",
    "FileSystemSource",
    "CmisSource", 
    "AlfrescoSource",
    "WebSource",
    "WikipediaSource",
    "YouTubeSource",
    "S3Source",
    "GCSSource",
    "AzureBlobSource",
    "OneDriveSource",
    "SharePointSource",
    "BoxSource",
    "GoogleDriveSource"
]

def __getattr__(name):
    """Lazy import of data sources to avoid loading unnecessary dependencies"""
    if name == "BaseDataSource":
        from .base import BaseDataSource
        return BaseDataSource
    elif name == "FileSystemSource":
        from .filesystem import FileSystemSource
        return FileSystemSource
    elif name == "CmisSource":
        from .cmis import CmisSource
        return CmisSource
    elif name == "AlfrescoSource":
        from .alfresco import AlfrescoSource
        return AlfrescoSource
    elif name == "WebSource":
        from .web import WebSource
        return WebSource
    elif name == "WikipediaSource":
        from .wikipedia import WikipediaSource
        return WikipediaSource
    elif name == "YouTubeSource":
        from .youtube import YouTubeSource
        return YouTubeSource
    elif name == "S3Source":
        from .s3 import S3Source
        return S3Source
    elif name == "GCSSource":
        from .gcs import GCSSource
        return GCSSource
    elif name == "AzureBlobSource":
        from .azure_blob import AzureBlobSource
        return AzureBlobSource
    elif name == "OneDriveSource":
        from .onedrive import OneDriveSource
        return OneDriveSource
    elif name == "SharePointSource":
        from .sharepoint import SharePointSource
        return SharePointSource
    elif name == "BoxSource":
        from .box import BoxSource
        return BoxSource
    elif name == "GoogleDriveSource":
        from .google_drive import GoogleDriveSource
        return GoogleDriveSource
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
