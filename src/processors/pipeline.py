"""
Real-time Log Processing Pipeline
"""
import asyncio
from typing import Dict, Any
from datetime import datetime
from sqlalchemy.exc import OperationalError
from loguru import logger

from src.storage.database import async_session_maker
from src.storage.models import LogEntry
from src.core.config import settings


class LogPipeline:
    """Async log processing pipeline"""
    
    def __init__(self):
        self.queue = asyncio.Queue(maxsize=settings.PROCESSING_QUEUE_SIZE)
        self.batch_size = settings.BATCH_SIZE
        self.is_running = False
        self.stats = {
            "processed": 0,
            "errors": 0,
            "avg_latency_ms": 0.0
        }
    
    async def enqueue(self, log_entry: Dict[str, Any]):
        """Add log entry to processing queue"""
        try:
            await self.queue.put(log_entry)
        except asyncio.QueueFull:
            logger.warning("Processing queue is full, dropping log entry")
            self.stats["errors"] += 1
    
    async def start(self):
        """Start the processing pipeline"""
        self.is_running = True
        logger.info("Log processing pipeline started")
        
        # Start multiple workers
        workers = []
        for i in range(settings.WORKER_THREADS):
            worker = asyncio.create_task(self._worker(i))
            workers.append(worker)
        
        # Wait for all workers
        await asyncio.gather(*workers, return_exceptions=True)
    
    async def _worker(self, worker_id: int):
        """Process logs from queue"""
        logger.info(f"Worker {worker_id} started")
        
        while self.is_running:
            try:
                batch = []
                
                # Collect batch
                for _ in range(self.batch_size):
                    try:
                        log_entry = await asyncio.wait_for(
                            self.queue.get(),
                            timeout=1.0
                        )
                        batch.append(log_entry)
                    except asyncio.TimeoutError:
                        break
                
                if batch:
                    await self._process_batch(batch)
                
            except Exception as e:
                logger.error(f"Error in worker {worker_id}: {e}")
                await asyncio.sleep(1)
    
    async def _process_batch(self, batch: list):
        """Process a batch of log entries"""
        start_time = datetime.utcnow()
        
        try:
            async with async_session_maker() as session:
                # Calculate processing latency for batch
                latency_ms = (datetime.utcnow() - start_time).total_seconds() * 1000

                for log_data in batch:
                    per_log_latency = latency_ms / len(batch) if batch else 0.0
                    log_entry = LogEntry(
                        timestamp=log_data.get("timestamp", datetime.utcnow()),
                        source=log_data.get("source", "unknown"),
                        level=log_data.get("level", "INFO"),
                        message=log_data.get("message", ""),
                        raw_log=log_data.get("raw_log", ""),
                        extra_metadata=str(log_data.get("metadata", {})),
                        processed_at=datetime.utcnow(),
                        processing_time_ms=per_log_latency
                    )
                    session.add(log_entry)
                    self.stats["processed"] += 1
                    log_data["processing_time_ms"] = per_log_latency

                # Commit with simple retry to handle SQLite busy/transaction errors
                for attempt in range(3):
                    try:
                        await session.commit()
                        break
                    except OperationalError as oe:
                        if attempt < 2:
                            logger.warning(f"Commit retry due to OperationalError: {oe}")
                            await asyncio.sleep(0.05 * (attempt + 1))
                        else:
                            raise

                # Update moving average latency
                self.stats["avg_latency_ms"] = (
                    self.stats["avg_latency_ms"] * 0.9 + latency_ms * 0.1
                )
                
        except Exception as e:
            logger.error(f"Error processing batch: {e}")
            self.stats["errors"] += 1
    
    async def stop(self):
        """Stop the processing pipeline"""
        self.is_running = False
        logger.info("Log processing pipeline stopped")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get pipeline statistics"""
        return {
            "queue_size": self.queue.qsize(),
            **self.stats
        }
