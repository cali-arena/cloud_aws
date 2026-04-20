from src.config import get_settings
from src.storage.s3_client import S3Storage
from src.storage.local_storage import LocalStorage

def get_storage():
    settings = get_settings()
    if settings.execution_mode == 'S3':
        return S3Storage()
    else:
        return LocalStorage()
