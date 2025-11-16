"""
Database Models and Schema
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Float, Boolean, Text, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func

Base = declarative_base()


class LogEntry(Base):
    """Log entry model"""
    __tablename__ = "log_entries"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    source = Column(String(255), index=True)
    level = Column(String(50), index=True)
    message = Column(Text)
    raw_log = Column(Text)
    extra_metadata = Column(Text)  # JSON string (formerly 'metadata')
    
    # Processing info
    processed_at = Column(DateTime, default=datetime.utcnow)
    processing_time_ms = Column(Float)
    
    # AI analysis
    anomaly_score = Column(Float, default=0.0, index=True)
    is_anomaly = Column(Boolean, default=False, index=True)
    pattern_id = Column(String(100), index=True)
    
    created_at = Column(DateTime, server_default=func.now())
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_timestamp_source', 'timestamp', 'source'),
        Index('idx_level_anomaly', 'level', 'is_anomaly'),
    )


class Pattern(Base):
    """Detected log pattern model"""
    __tablename__ = "patterns"
    
    id = Column(Integer, primary_key=True, index=True)
    pattern_id = Column(String(100), unique=True, index=True)
    pattern_type = Column(String(50))
    description = Column(Text)
    confidence = Column(Float)
    occurrences = Column(Integer, default=1)
    
    first_seen = Column(DateTime, default=datetime.utcnow)
    last_seen = Column(DateTime, default=datetime.utcnow)
    
    # Pattern characteristics
    severity = Column(String(50))
    keywords = Column(Text)  # JSON string
    
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=datetime.utcnow)


class Metric(Base):
    """System metrics model"""
    __tablename__ = "metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    metric_name = Column(String(100), index=True)
    metric_value = Column(Float)
    unit = Column(String(50))
    
    # Additional context
    source = Column(String(255))
    tags = Column(Text)  # JSON string
    
    created_at = Column(DateTime, server_default=func.now())
    
    __table_args__ = (
        Index('idx_metric_timestamp', 'metric_name', 'timestamp'),
    )


class Alert(Base):
    """Alert model"""
    __tablename__ = "alerts"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    alert_type = Column(String(100), index=True)
    severity = Column(String(50), index=True)
    message = Column(Text)
    
    # Resolution
    is_resolved = Column(Boolean, default=False, index=True)
    resolved_at = Column(DateTime, nullable=True)
    
    # Context
    source = Column(String(255))
    extra_metadata = Column(Text)  # JSON string (formerly 'metadata')
    
    created_at = Column(DateTime, server_default=func.now())
