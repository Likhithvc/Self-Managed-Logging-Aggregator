"""
API-based Log Collector
"""
import asyncio
from typing import AsyncGenerator, Dict, Any
from datetime import datetime
import httpx
from loguru import logger

from src.collectors.base import BaseCollector


class APICollector(BaseCollector):
    """Collects logs from external APIs"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__("APICollector", config)
        self.endpoint = config.get("endpoint")
        self.interval = config.get("interval", 10)
        self.headers = config.get("headers", {})
        self.auth = config.get("auth")
        self.timeout = config.get("timeout", 30)
    
    async def collect(self) -> AsyncGenerator[Dict[str, Any], None]:
        """Collect logs from API"""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            while self.is_running:
                try:
                    # Make API request
                    response = await client.get(
                        self.endpoint,
                        headers=self.headers,
                        auth=self.auth
                    )
                    
                    if response.status_code == 200:
                        data = response.json()
                        
                        # Process response
                        logs = self._process_response(data)
                        for log_entry in logs:
                            self._update_stats(success=True)
                            yield log_entry
                    else:
                        logger.warning(f"API returned status {response.status_code}")
                        self._update_stats(success=False)
                    
                    await asyncio.sleep(self.interval)
                    
                except Exception as e:
                    logger.error(f"Error collecting from API: {e}")
                    self._update_stats(success=False)
                    await asyncio.sleep(self.interval)
    
    def _process_response(self, data: Any) -> list:
        """Process API response into log entries"""
        logs = []
        
        # Handle different response formats
        if isinstance(data, list):
            items = data
        elif isinstance(data, dict):
            items = data.get("logs", [data])
        else:
            return logs
        
        for item in items:
            if isinstance(item, dict):
                logs.append({
                    "timestamp": self._parse_timestamp(item.get("timestamp")),
                    "source": item.get("source", self.endpoint),
                    "level": item.get("level", "INFO"),
                    "message": item.get("message", str(item)),
                    "raw_log": str(item),
                    "metadata": {
                        "collector": self.name,
                        "api_endpoint": self.endpoint,
                        **item.get("metadata", {})
                    }
                })
        
        return logs
    
    def _parse_timestamp(self, ts: Any) -> datetime:
        """Parse timestamp from various formats"""
        if isinstance(ts, datetime):
            return ts
        elif isinstance(ts, str):
            try:
                return datetime.fromisoformat(ts.replace('Z', '+00:00'))
            except:
                pass
        
        return datetime.utcnow()
