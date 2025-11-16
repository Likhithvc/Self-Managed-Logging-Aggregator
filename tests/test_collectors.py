"""
Unit Tests for Log Collectors
"""
import pytest
import asyncio
from datetime import datetime
from pathlib import Path
import tempfile
import os

from src.collectors.file_collector import FileCollector
from src.collectors.system_collector import SystemCollector


@pytest.mark.asyncio
async def test_file_collector_initialization():
    """Test file collector initialization"""
    config = {
        "path": "./test_logs",
        "pattern": "*.log",
        "recursive": True,
        "interval": 5
    }
    
    collector = FileCollector(config)
    assert collector.name == "FileCollector"
    assert collector.is_running == False


@pytest.mark.asyncio
async def test_file_collector_reads_logs():
    """Test file collector reads log files"""
    # Create temporary log file
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test.log"
        log_file.write_text("2024-01-01 10:00:00 INFO Test log message\n")
        
        config = {
            "path": tmpdir,
            "pattern": "*.log",
            "recursive": False,
            "interval": 1
        }
        
        collector = FileCollector(config)
        await collector.start()
        
        # Collect logs
        logs = []
        async for log in collector.collect():
            logs.append(log)
            if len(logs) >= 1:
                break
        
        await collector.stop()
        
        assert len(logs) == 1
        assert "Test log message" in logs[0]["message"]


@pytest.mark.asyncio
async def test_system_collector():
    """Test system collector"""
    config = {
        "interval": 1,
        "collect_metrics": True
    }
    
    collector = SystemCollector(config)
    await collector.start()
    
    # Collect metrics
    metrics = []
    async for metric in collector.collect():
        metrics.append(metric)
        if len(metrics) >= 3:
            break
    
    await collector.stop()
    
    assert len(metrics) >= 3
    assert any("cpu" in m["metadata"]["metric_name"] for m in metrics)


@pytest.mark.asyncio
async def test_collector_stats():
    """Test collector statistics tracking"""
    config = {
        "interval": 1,
        "collect_metrics": True
    }
    
    collector = SystemCollector(config)
    
    # Get initial stats
    stats = collector.get_stats()
    assert stats["name"] == "SystemCollector"
    assert stats["logs_collected"] == 0
