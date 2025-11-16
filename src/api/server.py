"""
FastAPI Server for Metrics and Monitoring
"""
from fastapi import FastAPI, HTTPException
from fastapi.responses import PlainTextResponse, JSONResponse
from typing import Dict, Any
from datetime import datetime, timedelta
from loguru import logger

from src.core.config import settings
from src.storage.database import async_session_maker
from src.storage.models import LogEntry, Pattern, Metric, Alert
from prometheus_client import generate_latest
from sqlalchemy import select, func


def create_app() -> FastAPI:
    """Create FastAPI application"""
    
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="AI-Driven Log Aggregator - Intelligent log monitoring and analysis"
    )
    
    # Avoid creating a new MetricsCollector instance (already started in background tasks)
    # Build summary directly from stored metrics/logs to prevent Prometheus duplicate registration.

    async def _build_metrics_summary() -> Dict[str, Any]:
        summary = {}
        try:
            async with async_session_maker() as session:
                cutoff_time = datetime.utcnow() - timedelta(hours=24)
                result = await session.execute(
                    select(Metric)
                    .where(Metric.timestamp >= cutoff_time)
                    .order_by(Metric.timestamp.desc())
                    .limit(200)
                )
                metrics = result.scalars().all()
                for m in metrics:
                    summary.setdefault(m.metric_name, []).append({
                        "timestamp": m.timestamp.isoformat(),
                        "value": m.metric_value,
                        "unit": m.unit
                    })
        except Exception as e:
            logger.error(f"Error building metrics summary: {e}")
        return summary
    
    @app.get("/")
    async def root():
        """Root endpoint"""
        return {
            "name": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "status": "running",
            "timestamp": datetime.utcnow().isoformat()
        }
    
    @app.get("/health")
    async def health_check():
        """Enhanced health check with counts"""
        try:
            async with async_session_maker() as session:
                total_logs = (await session.execute(select(func.count(LogEntry.id)))).scalar() or 0
                total_anomalies = (await session.execute(select(func.count(LogEntry.id)).where(LogEntry.is_anomaly == True))).scalar() or 0
                total_alerts = (await session.execute(select(func.count(Alert.id)))).scalar() or 0
                open_alerts = (await session.execute(select(func.count(Alert.id)).where(Alert.is_resolved == False))).scalar() or 0
                patterns = (await session.execute(select(func.count(Pattern.id)))).scalar() or 0
            status = "ok"
            if open_alerts > 0 or total_anomalies > 0:
                status = "degraded"
            return {
                "status": status,
                "timestamp": datetime.utcnow().isoformat(),
                "counts": {
                    "logs": total_logs,
                    "anomalies": total_anomalies,
                    "alerts": total_alerts,
                    "open_alerts": open_alerts,
                    "patterns": patterns
                }
            }
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            raise HTTPException(status_code=500, detail="unhealthy")
    
    @app.get("/metrics")
    async def get_metrics():
        """Get application metrics in JSON format"""
        try:
            summary = await _build_metrics_summary()
            
            async with async_session_maker() as session:
                # Get log counts
                result = await session.execute(
                    select(func.count(LogEntry.id))
                )
                total_logs = result.scalar() or 0
                
                # Get anomaly counts
                result = await session.execute(
                    select(func.count(LogEntry.id))
                    .where(LogEntry.is_anomaly == True)
                )
                total_anomalies = result.scalar() or 0
                
                # Get pattern counts
                result = await session.execute(
                    select(func.count(Pattern.id))
                )
                total_patterns = result.scalar() or 0
            
            return {
                "timestamp": datetime.utcnow().isoformat(),
                "total_logs": total_logs,
                "total_anomalies": total_anomalies,
                "total_patterns": total_patterns,
                "metrics": summary
            }
            
        except Exception as e:
            logger.error(f"Error getting metrics: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    @app.get("/metrics/prometheus", response_class=PlainTextResponse)
    async def prometheus_metrics():
        """Get metrics in Prometheus format"""
        return generate_latest().decode("utf-8")
    
    @app.get("/logs")
    async def get_logs(
        limit: int = 100,
        offset: int = 0,
        level: str = None,
        anomaly: bool = None
    ):
        """Get logs with filtering"""
        try:
            async with async_session_maker() as session:
                query = select(LogEntry).order_by(LogEntry.timestamp.desc())
                
                if level:
                    query = query.where(LogEntry.level == level.upper())
                
                if anomaly is not None:
                    query = query.where(LogEntry.is_anomaly == anomaly)
                
                query = query.limit(limit).offset(offset)
                
                result = await session.execute(query)
                logs = result.scalars().all()
                
                return {
                    "logs": [
                        {
                            "id": log.id,
                            "timestamp": log.timestamp.isoformat(),
                            "source": log.source,
                            "level": log.level,
                            "message": log.message,
                            "anomaly_score": log.anomaly_score,
                            "is_anomaly": log.is_anomaly
                        }
                        for log in logs
                    ],
                    "limit": limit,
                    "offset": offset
                }
                
        except Exception as e:
            logger.error(f"Error getting logs: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    @app.get("/patterns")
    async def get_patterns(limit: int = 50):
        """Get detected patterns"""
        try:
            async with async_session_maker() as session:
                result = await session.execute(
                    select(Pattern)
                    .order_by(Pattern.last_seen.desc())
                    .limit(limit)
                )
                patterns = result.scalars().all()
                
                return {
                    "patterns": [
                        {
                            "id": pattern.id,
                            "pattern_id": pattern.pattern_id,
                            "description": pattern.description,
                            "confidence": pattern.confidence,
                            "occurrences": pattern.occurrences,
                            "severity": pattern.severity,
                            "first_seen": pattern.first_seen.isoformat(),
                            "last_seen": pattern.last_seen.isoformat()
                        }
                        for pattern in patterns
                    ]
                }
                
        except Exception as e:
            logger.error(f"Error getting patterns: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    @app.get("/alerts")
    async def get_alerts(
        limit: int = 50,
        resolved: bool = None
    ):
        """Get alerts"""
        try:
            async with async_session_maker() as session:
                query = select(Alert).order_by(Alert.timestamp.desc())
                
                if resolved is not None:
                    query = query.where(Alert.is_resolved == resolved)
                
                query = query.limit(limit)
                
                result = await session.execute(query)
                alerts = result.scalars().all()
                
                return {
                    "alerts": [
                        {
                            "id": alert.id,
                            "timestamp": alert.timestamp.isoformat(),
                            "type": alert.alert_type,
                            "severity": alert.severity,
                            "message": alert.message,
                            "is_resolved": alert.is_resolved
                        }
                        for alert in alerts
                    ]
                }
                
        except Exception as e:
            logger.error(f"Error getting alerts: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    @app.get("/stats")
    async def get_stats():
        """Get system statistics"""
        try:
            import psutil
            
            async with async_session_maker() as session:
                # Get log stats for last hour
                cutoff_time = datetime.utcnow() - timedelta(hours=1)
                
                result = await session.execute(
                    select(func.count(LogEntry.id))
                    .where(LogEntry.timestamp >= cutoff_time)
                )
                logs_last_hour = result.scalar() or 0
                
                result = await session.execute(
                    select(func.avg(LogEntry.processing_time_ms))
                    .where(LogEntry.timestamp >= cutoff_time)
                )
                avg_latency = result.scalar() or 0
            
            return {
                "system": {
                    "cpu_percent": psutil.cpu_percent(),
                    "memory_percent": psutil.virtual_memory().percent,
                    "disk_percent": psutil.disk_usage('/').percent
                },
                "application": {
                    "logs_last_hour": logs_last_hour,
                    "avg_latency_ms": round(avg_latency, 2)
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting stats: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    return app
