"""
File-based Log Collector
"""
import asyncio
import re
from pathlib import Path
from typing import AsyncGenerator, Dict, Any
from datetime import datetime
import aiofiles
from loguru import logger

from src.collectors.base import BaseCollector


class FileCollector(BaseCollector):
    """Collects logs from files"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__("FileCollector", config)
        self.log_dir = Path(config.get("path", "./logs"))
        self.pattern = config.get("pattern", "*.log")
        self.recursive = config.get("recursive", True)
        self._file_positions = {}
        
        # Ensure log directory exists
        self.log_dir.mkdir(parents=True, exist_ok=True)
    
    async def collect(self) -> AsyncGenerator[Dict[str, Any], None]:
        """Collect logs from files"""
        while self.is_running:
            try:
                # Find log files
                files = self._find_log_files()
                
                for file_path in files:
                    async for log_entry in self._read_file(file_path):
                        self._update_stats(success=True)
                        yield log_entry
                
                # Wait before next collection
                await asyncio.sleep(self.config.get("interval", 5))
                
            except Exception as e:
                logger.error(f"Error in file collection: {e}")
                self._update_stats(success=False)
                await asyncio.sleep(5)
    
    def _find_log_files(self) -> list:
        """Find log files matching the pattern"""
        if self.recursive:
            return list(self.log_dir.rglob(self.pattern))
        else:
            return list(self.log_dir.glob(self.pattern))
    
    async def _read_file(self, file_path: Path) -> AsyncGenerator[Dict[str, Any], None]:
        """Read new lines from a log file"""
        try:
            # Get last read position
            last_pos = self._file_positions.get(str(file_path), 0)
            
            async with aiofiles.open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                # Seek to last position
                await f.seek(last_pos)
                
                # Read new lines
                async for line in f:
                    line = line.strip()
                    if line:
                        yield self._parse_log_line(line, str(file_path))
                
                # Update position
                self._file_positions[str(file_path)] = await f.tell()
                
        except Exception as e:
            logger.error(f"Error reading file {file_path}: {e}")
    
    def _parse_log_line(self, line: str, source: str) -> Dict[str, Any]:
        """Parse a log line into structured data"""
        # Try to extract log level
        level = self._extract_level(line)
        
        # Try to extract timestamp
        timestamp = self._extract_timestamp(line) or datetime.utcnow()
        
        return {
            "timestamp": timestamp,
            "source": source,
            "level": level,
            "message": line,
            "raw_log": line,
            "metadata": {
                "collector": self.name,
                "file": source
            }
        }
    
    def _extract_level(self, line: str) -> str:
        """Extract log level from line"""
        levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL", "FATAL"]
        line_upper = line.upper()
        
        for level in levels:
            if level in line_upper:
                return level
        
        return "INFO"
    
    def _extract_timestamp(self, line: str) -> datetime | None:
        """Try to extract timestamp from log line"""
        # Common timestamp patterns
        patterns = [
            r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}',
            r'\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2}',
            r'\[\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, line)
            if match:
                try:
                    ts_str = match.group().strip('[]')
                    # Try different formats
                    for fmt in ['%Y-%m-%d %H:%M:%S', '%Y/%m/%d %H:%M:%S', '%Y-%m-%dT%H:%M:%S']:
                        try:
                            return datetime.strptime(ts_str, fmt)
                        except:
                            continue
                except:
                    pass
        
        return None
