"""
Configuration Management
"""
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field
import yaml
from pathlib import Path


class Settings(BaseSettings):
    """Application settings loaded from environment and config files"""
    
    # Application
    APP_NAME: str = "AI-Log-Aggregator"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/logs.db"
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    
    # Log Collection
    LOG_SOURCES_DIR: str = "./logs"
    LOG_PATTERN: str = "*.log"
    LOG_COLLECTION_INTERVAL: int = 5
    MAX_LOG_SIZE_MB: int = 100
    
    # AI/ML
    AI_MODEL_PATH: str = "./models"
    ANOMALY_THRESHOLD: float = 0.85
    PATTERN_MIN_CONFIDENCE: float = 0.75
    ENABLE_AUTO_LEARNING: bool = True
    
    # Processing
    PROCESSING_QUEUE_SIZE: int = 10000
    WORKER_THREADS: int = 4
    BATCH_SIZE: int = 100
    MAX_RETRY_ATTEMPTS: int = 3
    
    # Metrics
    METRICS_ENABLED: bool = True
    METRICS_INTERVAL: int = 60
    LATENCY_THRESHOLD_MS: int = 1000
    COMPLETENESS_THRESHOLD: float = 0.95
    
    # Storage
    DATA_RETENTION_DAYS: int = 30
    BACKUP_ENABLED: bool = True
    BACKUP_INTERVAL_HOURS: int = 24
    
    # AWS
    AWS_REGION: str = "us-east-1"
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    S3_BACKUP_BUCKET: Optional[str] = None
    
    # Kubernetes
    K8S_NAMESPACE: str = "default"
    K8S_REPLICAS: int = 3
    
    # Monitoring
    ENABLE_PROMETHEUS: bool = True
    PROMETHEUS_PORT: int = 9090
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


def load_yaml_config(config_path: str = "config/config.yaml") -> dict:
    """Load configuration from YAML file"""
    path = Path(config_path)
    if path.exists():
        with open(path, 'r') as f:
            return yaml.safe_load(f)
    return {}


# Global settings instance
settings = Settings()
yaml_config = load_yaml_config()
