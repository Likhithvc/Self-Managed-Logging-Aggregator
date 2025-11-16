"""
AI-powered Anomaly Detection
"""
import asyncio
import pickle
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime, timedelta
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.cluster import DBSCAN
from sklearn.feature_extraction.text import TfidfVectorizer
from loguru import logger

from src.core.config import settings, yaml_config
from src.storage.database import async_session_maker
from src.storage.models import LogEntry, Pattern
from sqlalchemy import select


class AnomalyDetector:
    """AI-powered anomaly detection and pattern recognition"""
    
    def __init__(self):
        self.config = yaml_config.get("ai_detection", {})
        self.model_path = Path(settings.AI_MODEL_PATH)
        self.model_path.mkdir(parents=True, exist_ok=True)
        
        # Models
        self.isolation_forest = None
        self.vectorizer = TfidfVectorizer(max_features=100)
        self.model_fitted = False  # track if isolation forest has been trained
        
        # Configuration
        self.anomaly_threshold = self.config.get("anomaly_detection", {}).get("threshold", 0.85)
        self.contamination = self.config.get("anomaly_detection", {}).get("contamination", 0.1)
        self.min_confidence = self.config.get("pattern_recognition", {}).get("min_confidence", 0.75)
        
        # Training data buffer
        self.training_buffer = []
        self.buffer_size = 1000
        
        # Load or initialize models
        self._initialize_models()
    
    def _initialize_models(self):
        """Initialize or load ML models"""
        model_file = self.model_path / "isolation_forest.pkl"
        
        if model_file.exists():
            try:
                with open(model_file, 'rb') as f:
                    self.isolation_forest = pickle.load(f)
                logger.info("Loaded pre-trained anomaly detection model")
            except Exception as e:
                logger.warning(f"Failed to load model: {e}")
                self._create_new_model()
        else:
            self._create_new_model()
    
    def _create_new_model(self):
        """Create a new anomaly detection model"""
        self.isolation_forest = IsolationForest(
            contamination=self.contamination,
            random_state=42,
            n_estimators=100
        )
        logger.info("Created new anomaly detection model")
    
    async def start(self):
        """Start the anomaly detection service"""
        logger.info("Starting AI anomaly detector...")
        
        while True:
            try:
                # Process recent logs
                await self._process_recent_logs()
                
                # Train model if enough data
                if len(self.training_buffer) >= self.buffer_size:
                    await self._train_model()
                
                # Detect patterns
                await self._detect_patterns()
                
                # Wait before next iteration
                update_interval = self.config.get("auto_learning", {}).get("update_interval", 3600)
                await asyncio.sleep(update_interval)
                
            except Exception as e:
                logger.error(f"Error in anomaly detection: {e}")
                await asyncio.sleep(60)
    
    async def _process_recent_logs(self):
        """Process recent logs for anomaly detection"""
        try:
            async with async_session_maker() as session:
                # Get logs from last hour without anomaly scores
                cutoff_time = datetime.utcnow() - timedelta(hours=1)
                
                result = await session.execute(
                    select(LogEntry)
                    .where(LogEntry.timestamp >= cutoff_time)
                    .where(LogEntry.anomaly_score == 0.0)
                    .limit(100)
                )
                logs = result.scalars().all()
                
                if not logs:
                    return
                
                # Extract features and detect anomalies
                for log in logs:
                    # Only score if model fitted; else queue for training
                    if self.model_fitted:
                        anomaly_score = await self._calculate_anomaly_score(log)
                        log.anomaly_score = anomaly_score
                        log.is_anomaly = anomaly_score > self.anomaly_threshold
                    else:
                        log.anomaly_score = 0.0
                        log.is_anomaly = False
                    
                    # Add to training buffer
                    self.training_buffer.append({
                        "message": log.message,
                        "level": log.level,
                        "source": log.source
                    })
                    
                    # Keep buffer size limited
                    if len(self.training_buffer) > self.buffer_size * 2:
                        self.training_buffer = self.training_buffer[-self.buffer_size:]
                
                await session.commit()
                logger.info(f"Processed {len(logs)} logs for anomaly detection")

                # Attempt initial training sooner (warm-up) if not fitted
                if not self.model_fitted and len(self.training_buffer) >= 100:
                    await self._train_model(initial=True)
                
        except Exception as e:
            logger.error(f"Error processing recent logs: {e}")
    
    async def _calculate_anomaly_score(self, log: LogEntry) -> float:
        """Calculate anomaly score for a log entry"""
        try:
            if self.isolation_forest is None or not self.model_fitted:
                return 0.0
            
            # Extract features
            features = self._extract_features(log)
            
            # Predict anomaly score
            score = self.isolation_forest.decision_function([features])[0]
            
            # Normalize to 0-1 range
            normalized_score = 1 / (1 + np.exp(score))
            
            return float(normalized_score)
            
        except Exception as e:
            logger.error(f"Error calculating anomaly score: {e}")
            return 0.0
    
    def _extract_features(self, log: LogEntry) -> List[float]:
        """Extract numerical features from log entry"""
        features = []
        
        # Message length
        features.append(len(log.message))
        
        # Level encoding
        level_map = {"DEBUG": 0, "INFO": 1, "WARNING": 2, "ERROR": 3, "CRITICAL": 4, "FATAL": 5}
        features.append(level_map.get(log.level, 1))
        
        # Hour of day
        features.append(log.timestamp.hour)
        
        # Day of week
        features.append(log.timestamp.weekday())
        
        # Keywords count
        error_keywords = ["error", "exception", "failed", "critical", "fatal"]
        keyword_count = sum(1 for kw in error_keywords if kw in log.message.lower())
        features.append(keyword_count)
        
        return features
    
    async def _train_model(self, initial: bool = False):
        """Train the anomaly detection model. If initial=True uses lower threshold."""
        try:
            minimum = 100 if initial else 500
            if len(self.training_buffer) < minimum:
                return
            
            logger.info(f"Training model with {len(self.training_buffer)} samples...")
            
            # Prepare training data
            X = []
            for item in self.training_buffer:
                # Create pseudo log entry
                pseudo_log = type('obj', (object,), {
                    'message': item['message'],
                    'level': item['level'],
                    'timestamp': datetime.utcnow()
                })
                X.append(self._extract_features(pseudo_log))
            
            # Train model
            self.isolation_forest.fit(X)
            self.model_fitted = True
            
            # Save model
            model_file = self.model_path / "isolation_forest.pkl"
            with open(model_file, 'wb') as f:
                pickle.dump(self.isolation_forest, f)
            
            logger.info("Model training completed and saved")
            
        except Exception as e:
            logger.error(f"Error training model: {e}")
    
    async def _detect_patterns(self):
        """Detect patterns in logs using clustering"""
        try:
            async with async_session_maker() as session:
                # Get recent anomalous logs
                cutoff_time = datetime.utcnow() - timedelta(days=1)
                
                result = await session.execute(
                    select(LogEntry)
                    .where(LogEntry.timestamp >= cutoff_time)
                    .where(LogEntry.is_anomaly == True)
                    .limit(500)
                )
                logs = result.scalars().all()
                
                if len(logs) < 10:
                    return
                
                # Vectorize messages
                messages = [log.message for log in logs]
                try:
                    vectors = self.vectorizer.fit_transform(messages)
                    
                    # Cluster similar logs
                    clustering = DBSCAN(eps=0.5, min_samples=3, metric='cosine')
                    clusters = clustering.fit_predict(vectors.toarray())
                    
                    # Create patterns from clusters
                    unique_clusters = set(clusters)
                    for cluster_id in unique_clusters:
                        if cluster_id == -1:  # Skip noise
                            continue
                        
                        # Get logs in this cluster
                        cluster_logs = [logs[i] for i, c in enumerate(clusters) if c == cluster_id]
                        
                        if len(cluster_logs) >= 3:
                            await self._create_pattern(cluster_logs, session)
                    
                    await session.commit()
                    logger.info(f"Detected {len(unique_clusters)} patterns")
                    
                except Exception as e:
                    logger.error(f"Error in clustering: {e}")
                
        except Exception as e:
            logger.error(f"Error detecting patterns: {e}")
    
    async def _create_pattern(self, logs: List[LogEntry], session):
        """Create or update a pattern from clustered logs"""
        try:
            # Generate pattern ID from common keywords
            keywords = self._extract_common_keywords(logs)
            pattern_id = "_".join(keywords[:3])
            
            # Check if pattern exists
            result = await session.execute(
                select(Pattern).where(Pattern.pattern_id == pattern_id)
            )
            pattern = result.scalar_one_or_none()
            
            if pattern:
                # Update existing pattern
                pattern.occurrences += len(logs)
                pattern.last_seen = datetime.utcnow()
            else:
                # Create new pattern
                pattern = Pattern(
                    pattern_id=pattern_id,
                    pattern_type="anomaly_cluster",
                    description=f"Pattern detected in {len(logs)} anomalous logs",
                    confidence=min(len(logs) / 10.0, 1.0),
                    occurrences=len(logs),
                    severity=logs[0].level,
                    keywords=",".join(keywords)
                )
                session.add(pattern)
            
        except Exception as e:
            logger.error(f"Error creating pattern: {e}")
    
    def _extract_common_keywords(self, logs: List[LogEntry]) -> List[str]:
        """Extract common keywords from logs"""
        from collections import Counter
        
        words = []
        for log in logs:
            # Simple word extraction
            log_words = [w.lower() for w in log.message.split() if len(w) > 3]
            words.extend(log_words)
        
        # Get most common
        counter = Counter(words)
        return [word for word, _ in counter.most_common(10)]
