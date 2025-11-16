"""
Alert Evaluator - Periodically evaluates alert rules and creates Alert records
"""
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, List
from loguru import logger
import re
import json

from sqlalchemy import select, func

from src.core.config import yaml_config
from src.storage.database import async_session_maker
from src.storage.models import LogEntry, Alert


class AlertEvaluator:
    """Evaluates configured alert rules against recent log/activity metrics"""

    def __init__(self, interval_seconds: int = 30):
        alerts_cfg = yaml_config.get("alerts", {})
        self.enabled = alerts_cfg.get("enabled", True)
        self.rules: List[Dict[str, Any]] = alerts_cfg.get("rules", [])
        self.interval = interval_seconds
        self.running = False
        # Cache last alert times to avoid spamming duplicates
        self.last_alert_times: Dict[str, datetime] = {}
        self.dedup_window_minutes = 10

    async def start(self):
        if not self.enabled:
            logger.info("Alert evaluator disabled by configuration")
            return
        logger.info("Alert evaluator started")
        self.running = True
        while self.running:
            try:
                await self.evaluate_rules()
            except Exception as e:
                logger.error(f"Alert evaluation error: {e}")
            await asyncio.sleep(self.interval)

    async def stop(self):
        self.running = False
        logger.info("Alert evaluator stopped")

    async def evaluate_rules(self):
        """Evaluate each rule and create alerts if conditions met"""
        metrics = await self._collect_metrics()
        for rule in self.rules:
            name = rule.get("name", "unknown")
            condition = rule.get("condition", "")
            severity = rule.get("severity", "warning")

            if not condition:
                continue

            if not self._should_emit(name):
                continue

            triggered = False
            try:
                triggered = self._evaluate_condition(condition, metrics)
            except Exception as e:
                logger.error(f"Failed evaluating rule {name}: {e}")
                continue

            if triggered:
                await self._create_alert(name, severity, metrics)
                self.last_alert_times[name] = datetime.utcnow()

    async def _collect_metrics(self) -> Dict[str, Any]:
        """Collect recent metrics for rule evaluation"""
        now = datetime.utcnow()
        five_min_cutoff = now - timedelta(minutes=5)
        thirty_min_cutoff = now - timedelta(minutes=30)

        avg_latency = 0.0
        completeness = 1.0  # simplistic placeholder
        anomaly_score = 0.0
        anomalies_count = 0

        try:
            async with async_session_maker() as session:
                # Average latency from processing_time_ms last 5 minutes
                res = await session.execute(
                    select(func.avg(LogEntry.processing_time_ms)).where(LogEntry.timestamp >= five_min_cutoff)
                )
                avg_latency = res.scalar() or 0.0

                # Completeness heuristic: if no logs last minute, mark as 0
                minute_cutoff = now - timedelta(minutes=1)
                res = await session.execute(select(func.count(LogEntry.id)).where(LogEntry.timestamp >= minute_cutoff))
                logs_last_minute = res.scalar() or 0
                if logs_last_minute == 0:
                    completeness = 0.0

                # Anomaly score: average anomaly_score last 30 minutes
                res = await session.execute(
                    select(func.avg(LogEntry.anomaly_score)).where(LogEntry.timestamp >= thirty_min_cutoff)
                )
                anomaly_score = res.scalar() or 0.0

                res = await session.execute(
                    select(func.count(LogEntry.id)).where(LogEntry.is_anomaly == True).where(LogEntry.timestamp >= thirty_min_cutoff)
                )
                anomalies_count = res.scalar() or 0
        except Exception as e:
            logger.error(f"Metric collection error: {e}")

        return {
            "latency": avg_latency,
            "completeness": completeness,
            "anomaly_score": anomaly_score,
            "anomalies_count": anomalies_count,
            "timestamp": now.isoformat()
        }

    def _evaluate_condition(self, condition: str, metrics: Dict[str, Any]) -> bool:
        """Evaluate simple condition expressions like 'latency > 1000'"""
        # Supported operators: >, <, >=, <=
        pattern = r"^(\w+)\s*(>=|<=|>|<)\s*([0-9]*\.?[0-9]+)$"
        match = re.match(pattern, condition.strip())
        if not match:
            logger.warning(f"Unsupported condition format: {condition}")
            return False
        key, op, value_str = match.groups()
        value = float(value_str)
        metric_val = float(metrics.get(key, 0.0))
        if op == ">":
            return metric_val > value
        if op == "<":
            return metric_val < value
        if op == ">=":
            return metric_val >= value
        if op == "<=":
            return metric_val <= value
        return False

    def _should_emit(self, rule_name: str) -> bool:
        last_time = self.last_alert_times.get(rule_name)
        if not last_time:
            return True
        return (datetime.utcnow() - last_time) > timedelta(minutes=self.dedup_window_minutes)

    async def _create_alert(self, alert_type: str, severity: str, metrics: Dict[str, Any]):
        message = f"Rule '{alert_type}' triggered (severity={severity})"
        try:
            async with async_session_maker() as session:
                alert = Alert(
                    alert_type=alert_type,
                    severity=severity,
                    message=message,
                    source="alert_evaluator",
                    extra_metadata=json.dumps(metrics)
                )
                session.add(alert)
                await session.commit()
            logger.warning(f"ALERT: {message} metrics={metrics}")
        except Exception as e:
            logger.error(f"Failed to create alert for {alert_type}: {e}")