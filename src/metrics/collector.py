"""
Metrics Collection and Monitoring
"""
import asyncio
from typing import Dict, Any
from datetime import datetime, timedelta
import psutil
from prometheus_client import Counter, Gauge, Histogram, generate_latest
from loguru import logger

from src.storage.database import async_session_maker
from src.storage.models import LogEntry, Metric
from src.core.config import settings
from sqlalchemy import select, func


class MetricsCollector:
    """Collects and tracks system and application metrics"""
    
    def __init__(self):
        self.is_running = False
        
        # Prometheus metrics
        self.logs_collected = Counter(
            'logs_collected_total',
            'Total number of logs collected'
        )
        
        self.logs_processed = Counter(
            'logs_processed_total',
            'Total number of logs processed'
        )
        
        self.anomalies_detected = Counter(
            'anomalies_detected_total',
            'Total number of anomalies detected'
        )
        
        self.processing_latency = Histogram(
            'log_processing_latency_seconds',
            'Log processing latency in seconds'
        )
        
        self.queue_size = Gauge(
            'processing_queue_size',
            'Current processing queue size'
        )
        
        self.log_completeness = Gauge(
            'log_completeness_ratio',
            'Ratio of successfully processed logs'
        )
        
        self.cpu_usage = Gauge(
            'system_cpu_usage_percent',
            'CPU usage percentage'
        )
        
        self.memory_usage = Gauge(
            'system_memory_usage_percent',
            'Memory usage percentage'
        )
    
    async def start(self):
        """Start metrics collection"""
        self.is_running = True
        logger.info("Metrics collector started")
        
        while self.is_running:
            try:
                await self._collect_metrics()
                await asyncio.sleep(settings.METRICS_INTERVAL)
            except Exception as e:
                logger.error(f"Error collecting metrics: {e}")
                await asyncio.sleep(60)
    
    async def _collect_metrics(self):
        """Collect all metrics"""
        try:
            # System metrics
            await self._collect_system_metrics()
            
            # Application metrics
            await self._collect_app_metrics()
            
            # Log metrics
            await self._collect_log_metrics()
            
            # Persist metrics
            await self._persist_metrics()
            
        except Exception as e:
            logger.error(f"Error in metrics collection: {e}")
    
    async def _collect_system_metrics(self):
        """Collect system performance metrics"""
        try:
            # CPU
            cpu_percent = psutil.cpu_percent(interval=1)
            self.cpu_usage.set(cpu_percent)
            
            # Memory
            memory = psutil.virtual_memory()
            self.memory_usage.set(memory.percent)
            
        except Exception as e:
            logger.error(f"Error collecting system metrics: {e}")
    
    async def _collect_app_metrics(self):
        """Collect application metrics"""
        try:
            # These would be updated by other components
            pass
        except Exception as e:
            logger.error(f"Error collecting app metrics: {e}")
    
    async def _collect_log_metrics(self):
        """Collect log-specific metrics"""
        try:
            async with async_session_maker() as session:
                # Get logs from last hour
                cutoff_time = datetime.utcnow() - timedelta(hours=1)
                
                # Total logs
                result = await session.execute(
                    select(func.count(LogEntry.id))
                    .where(LogEntry.timestamp >= cutoff_time)
                )
                total_logs = result.scalar() or 0
                
                # Anomalies
                result = await session.execute(
                    select(func.count(LogEntry.id))
                    .where(LogEntry.timestamp >= cutoff_time)
                    .where(LogEntry.is_anomaly == True)
                )
                anomaly_count = result.scalar() or 0
                
                # Average processing time
                result = await session.execute(
                    select(func.avg(LogEntry.processing_time_ms))
                    .where(LogEntry.timestamp >= cutoff_time)
                )
                avg_latency = result.scalar() or 0
                
                # Calculate completeness (assuming we can detect missing logs)
                expected_logs = total_logs  # Would need actual expected count
                completeness = min(total_logs / max(expected_logs, 1), 1.0)
                
                # Update Prometheus metrics
                self.log_completeness.set(completeness)
                
                # Check thresholds
                if avg_latency > settings.LATENCY_THRESHOLD_MS:
                    logger.warning(f"High latency detected: {avg_latency:.2f}ms")
                
                if completeness < settings.COMPLETENESS_THRESHOLD:
                    logger.warning(f"Low completeness: {completeness:.2%}")
                
        except Exception as e:
            logger.error(f"Error collecting log metrics: {e}")
    
    async def _persist_metrics(self):
        """Persist metrics to database"""
        try:
            async with async_session_maker() as session:
                timestamp = datetime.utcnow()
                
                metrics = [
                    Metric(
                        timestamp=timestamp,
                        metric_name="cpu_usage",
                        metric_value=psutil.cpu_percent(),
                        unit="percent",
                        source="system"
                    ),
                    Metric(
                        timestamp=timestamp,
                        metric_name="memory_usage",
                        metric_value=psutil.virtual_memory().percent,
                        unit="percent",
                        source="system"
                    ),
                    Metric(
                        timestamp=timestamp,
                        metric_name="log_completeness",
                        metric_value=self.log_completeness._value.get(),
                        unit="ratio",
                        source="application"
                    ),
                ]
                
                session.add_all(metrics)
                await session.commit()
                
        except Exception as e:
            logger.error(f"Error persisting metrics: {e}")
    
    async def get_metrics_summary(self) -> Dict[str, Any]:
        """Get metrics summary"""
        try:
            async with async_session_maker() as session:
                # Get recent metrics
                cutoff_time = datetime.utcnow() - timedelta(hours=24)
                
                result = await session.execute(
                    select(Metric)
                    .where(Metric.timestamp >= cutoff_time)
                    .order_by(Metric.timestamp.desc())
                    .limit(100)
                )
                metrics = result.scalars().all()
                
                # Organize by metric name
                summary = {}
                for metric in metrics:
                    if metric.metric_name not in summary:
                        summary[metric.metric_name] = []
                    summary[metric.metric_name].append({
                        "timestamp": metric.timestamp.isoformat(),
                        "value": metric.metric_value,
                        "unit": metric.unit
                    })
                
                return summary
                
        except Exception as e:
            logger.error(f"Error getting metrics summary: {e}")
            return {}
    
    def get_prometheus_metrics(self) -> str:
        """Get metrics in Prometheus format"""
        return generate_latest().decode('utf-8')
    
    async def stop(self):
        """Stop metrics collection"""
        self.is_running = False
        logger.info("Metrics collector stopped")
