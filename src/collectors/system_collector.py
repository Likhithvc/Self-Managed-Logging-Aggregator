"""
System Log Collector
"""
import asyncio
import platform
from typing import AsyncGenerator, Dict, Any
from datetime import datetime
import psutil
from loguru import logger

from src.collectors.base import BaseCollector


class SystemCollector(BaseCollector):
    """Collects system logs and metrics"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__("SystemCollector", config)
        self.interval = config.get("interval", 60)
        self.collect_metrics = config.get("collect_metrics", True)
    
    async def collect(self) -> AsyncGenerator[Dict[str, Any], None]:
        """Collect system logs and metrics"""
        while self.is_running:
            try:
                # Collect system metrics
                if self.collect_metrics:
                    metrics = self._collect_system_metrics()
                    
                    for metric in metrics:
                        self._update_stats(success=True)
                        yield metric
                
                await asyncio.sleep(self.interval)
                
            except Exception as e:
                logger.error(f"Error collecting system metrics: {e}")
                self._update_stats(success=False)
                await asyncio.sleep(self.interval)
    
    def _collect_system_metrics(self) -> list:
        """Collect system performance metrics"""
        metrics = []
        timestamp = datetime.utcnow()
        
        try:
            # CPU metrics
            cpu_percent = psutil.cpu_percent(interval=1)
            metrics.append(self._create_metric_log(
                "cpu_usage",
                cpu_percent,
                timestamp,
                "WARNING" if cpu_percent > 80 else "INFO"
            ))
            
            # Memory metrics
            memory = psutil.virtual_memory()
            metrics.append(self._create_metric_log(
                "memory_usage",
                memory.percent,
                timestamp,
                "WARNING" if memory.percent > 80 else "INFO"
            ))
            
            # Disk metrics
            disk = psutil.disk_usage('/')
            metrics.append(self._create_metric_log(
                "disk_usage",
                disk.percent,
                timestamp,
                "WARNING" if disk.percent > 80 else "INFO"
            ))
            
            # Network metrics
            net_io = psutil.net_io_counters()
            metrics.append(self._create_metric_log(
                "network_bytes_sent",
                net_io.bytes_sent,
                timestamp,
                "INFO"
            ))
            metrics.append(self._create_metric_log(
                "network_bytes_recv",
                net_io.bytes_recv,
                timestamp,
                "INFO"
            ))
            
        except Exception as e:
            logger.error(f"Error collecting metrics: {e}")
        
        return metrics
    
    def _create_metric_log(
        self,
        metric_name: str,
        value: float,
        timestamp: datetime,
        level: str
    ) -> Dict[str, Any]:
        """Create a log entry for a system metric"""
        return {
            "timestamp": timestamp,
            "source": f"system/{platform.node()}",
            "level": level,
            "message": f"{metric_name}: {value:.2f}",
            "raw_log": f"{metric_name}={value}",
            "metadata": {
                "collector": self.name,
                "metric_name": metric_name,
                "metric_value": value,
                "hostname": platform.node(),
                "platform": platform.system()
            }
        }
