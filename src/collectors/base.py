"""
Base Log Collector Interface
"""
from abc import ABC, abstractmethod
from typing import AsyncGenerator, Dict, Any
from datetime import datetime
from loguru import logger


class BaseCollector(ABC):
    """Abstract base class for log collectors"""
    
    def __init__(self, name: str, config: Dict[str, Any]):
        self.name = name
        self.config = config
        self.is_running = False
        self._stats = {
            "logs_collected": 0,
            "errors": 0,
            "last_collection": None
        }
    
    @abstractmethod
    async def collect(self) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Collect logs from the source
        
        Yields:
            Dict containing log data with keys:
                - timestamp: datetime
                - source: str
                - level: str
                - message: str
                - raw_log: str
                - metadata: dict
        """
        pass
    
    async def start(self):
        """Start the collector"""
        self.is_running = True
        logger.info(f"Collector '{self.name}' started")
    
    async def stop(self):
        """Stop the collector"""
        self.is_running = False
        logger.info(f"Collector '{self.name}' stopped")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get collector statistics"""
        return {
            "name": self.name,
            "is_running": self.is_running,
            **self._stats
        }
    
    def _update_stats(self, success: bool = True):
        """Update collector statistics"""
        if success:
            self._stats["logs_collected"] += 1
        else:
            self._stats["errors"] += 1
        self._stats["last_collection"] = datetime.utcnow()
