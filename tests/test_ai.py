"""
Unit Tests for AI Detection
"""
import pytest
from datetime import datetime

from src.ai.detector import AnomalyDetector
from src.storage.models import LogEntry


@pytest.mark.asyncio
async def test_anomaly_detector_initialization():
    """Test anomaly detector initialization"""
    detector = AnomalyDetector()
    assert detector.isolation_forest is not None
    assert detector.anomaly_threshold > 0


def test_extract_features():
    """Test feature extraction from logs"""
    detector = AnomalyDetector()
    
    log = LogEntry(
        id=1,
        timestamp=datetime.utcnow(),
        source="test",
        level="ERROR",
        message="An error occurred in the system",
        raw_log="ERROR: An error occurred"
    )
    
    features = detector._extract_features(log)
    assert len(features) > 0
    assert isinstance(features, list)


def test_extract_common_keywords():
    """Test keyword extraction"""
    detector = AnomalyDetector()
    
    logs = [
        LogEntry(
            id=1,
            timestamp=datetime.utcnow(),
            source="test",
            level="ERROR",
            message="Database connection failed",
            raw_log="ERROR: Database connection failed"
        ),
        LogEntry(
            id=2,
            timestamp=datetime.utcnow(),
            source="test",
            level="ERROR",
            message="Database timeout error",
            raw_log="ERROR: Database timeout"
        )
    ]
    
    keywords = detector._extract_common_keywords(logs)
    assert "database" in [k.lower() for k in keywords]
