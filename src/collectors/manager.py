"""
Collector Manager - Manages all log collectors
"""
import asyncio
from typing import Dict, List, Any
from loguru import logger

from src.core.config import yaml_config
from src.core.config import settings
from src.collectors.file_collector import FileCollector
from src.collectors.api_collector import APICollector
from src.collectors.system_collector import SystemCollector
from src.processors.pipeline import LogPipeline


class CollectorManager:
    """Manages all log collectors"""
    
    def __init__(self):
        self.collectors = []
        self.pipeline = LogPipeline()
        self._initialize_collectors()
    
    def _initialize_collectors(self):
        """Initialize collectors from configuration"""
        # Get log collection config
        log_config = yaml_config.get("log_collection", {})
        sources = log_config.get("sources", [])
        
        # Add default file collector if no sources configured
        if not sources:
            sources = [{
                "type": "file",
                "path": "./logs",
                "pattern": "*.log",
                "recursive": True,
                "interval": 5
            }]
        
        # Collector feature flags
        api_enabled = yaml_config.get("collectors", {}).get("api_enabled", True)

        for source_config in sources:
            source_type = source_config.get("type")
            
            try:
                if source_type == "file":
                    collector = FileCollector(source_config)
                elif source_type == "api":
                    if not api_enabled:
                        logger.info("API collector disabled by configuration; skipping initialization")
                        continue
                    collector = APICollector(source_config)
                elif source_type == "syslog" or source_type == "system":
                    collector = SystemCollector(source_config)
                else:
                    logger.warning(f"Unknown collector type: {source_type}")
                    continue
                
                self.collectors.append(collector)
                logger.info(f"Initialized collector: {collector.name}")
                
            except Exception as e:
                logger.error(f"Failed to initialize collector {source_type}: {e}")
    
    async def start(self):
        """Start all collectors"""
        logger.info("Starting collector manager...")
        
        # Start pipeline first
        asyncio.create_task(self.pipeline.start())
        
        # Start all collectors
        tasks = []
        for collector in self.collectors:
            await collector.start()
            tasks.append(asyncio.create_task(self._run_collector(collector)))
        
        logger.info(f"Started {len(self.collectors)} collectors")
        
        # Wait for all collectors
        await asyncio.gather(*tasks, return_exceptions=True)
    
    async def _run_collector(self, collector):
        """Run a single collector"""
        try:
            async for log_entry in collector.collect():
                # Send to pipeline
                await self.pipeline.enqueue(log_entry)
        except Exception as e:
            logger.error(f"Error in collector {collector.name}: {e}")
    
    async def stop(self):
        """Stop all collectors"""
        logger.info("Stopping collectors...")
        for collector in self.collectors:
            await collector.stop()
        await self.pipeline.stop()
        logger.info("All collectors stopped")
    
    def get_stats(self) -> List[Dict[str, Any]]:
        """Get statistics from all collectors"""
        return [collector.get_stats() for collector in self.collectors]
