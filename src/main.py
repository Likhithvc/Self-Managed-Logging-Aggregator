"""
AI-Driven Log Aggregator Main Application
"""
import asyncio
import sys
from pathlib import Path
from loguru import logger

from src.core.config import settings
from src.api.server import create_app
from src.storage.database import init_database
from src.metrics.collector import MetricsCollector


async def setup_logging():
    """Configure application logging"""
    logger.remove()
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
        level="DEBUG" if settings.DEBUG else "INFO"
    )
    
    # Create logs directory
    Path("logs").mkdir(exist_ok=True)
    logger.add(
        "logs/app_{time:YYYY-MM-DD}.log",
        rotation="1 day",
        retention="30 days",
        compression="zip",
        level="INFO"
    )


async def initialize_components():
    """Initialize all application components"""
    logger.info("Initializing AI-Driven Log Aggregator...")
    
    # Initialize database
    await init_database()
    logger.info("Database initialized")
    
    # Create data directories
    Path("data").mkdir(exist_ok=True)
    Path("models").mkdir(exist_ok=True)
    Path("backups").mkdir(exist_ok=True)
    
    logger.info("Application components initialized successfully")


async def start_background_tasks():
    """Start background processing tasks"""
    from src.collectors.manager import CollectorManager
    from src.ai.detector import AnomalyDetector
    from src.alerts.evaluator import AlertEvaluator
    
    # Initialize collectors
    collector_manager = CollectorManager()
    
    # Initialize AI detector
    anomaly_detector = AnomalyDetector()
    
    # Initialize metrics collector
    metrics_collector = MetricsCollector()

    # Initialize alert evaluator
    alert_evaluator = AlertEvaluator()
    
    
    # Start all background tasks
    tasks = [
        asyncio.create_task(collector_manager.start()),  # manager starts its own pipeline
        asyncio.create_task(anomaly_detector.start()),
        asyncio.create_task(metrics_collector.start()),
        asyncio.create_task(alert_evaluator.start()),
    ]
    
    logger.info("Background tasks started")
    return tasks


async def main():
    """Main application entry point"""
    background_tasks = []
    try:
        # Setup logging
        await setup_logging()
        
        # Initialize components
        await initialize_components()
        
        # Start background tasks
        background_tasks = await start_background_tasks()
        
        # Create and start API server
        app = create_app()
        
        logger.info(f"Starting server on {settings.HOST}:{settings.PORT}")
        logger.info("="*60)
        logger.info(f"🚀 {settings.APP_NAME} v{settings.APP_VERSION}")
        logger.info(f"📊 Metrics: http://{settings.HOST}:{settings.PORT}/metrics")
        logger.info(f"📚 API Docs: http://{settings.HOST}:{settings.PORT}/docs")
        logger.info("="*60)
        
        # Start server
        import uvicorn
        config = uvicorn.Config(
            app,
            host=settings.HOST,
            port=settings.PORT,
            log_level="info",
            access_log=True
        )
        server = uvicorn.Server(config)
        
        # Run server
        logger.info("Entering uvicorn serve loop (diagnostic)")
        await server.serve()
        logger.warning(
            f"Uvicorn server exited. should_exit={server.should_exit} return_code={getattr(server, 'returncode', None)}"
        )
        
    except KeyboardInterrupt:
        logger.info("Shutdown signal received")
    except Exception as e:
        logger.exception(f"Fatal error: {e}")
        sys.exit(1)
    finally:
        logger.info("Shutting down gracefully...")
        # Cancel background tasks
        for task in background_tasks:
            try:
                task.cancel()
            except Exception:
                pass
        logger.info("Shutdown complete")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Interrupted by user. Shutdown complete.")
