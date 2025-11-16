"""
Sample Log Generator
Utility to generate sample log files for testing
"""
import random
from datetime import datetime, timedelta
from pathlib import Path


LOG_LEVELS = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
LOG_MESSAGES = [
    "Application started successfully",
    "Database connection established",
    "User authentication successful",
    "Request processed in {time}ms",
    "Cache hit for key {key}",
    "Configuration loaded",
    "Service health check passed",
    "Background job completed",
    "API request received from {ip}",
    "Transaction committed successfully",
]

ERROR_MESSAGES = [
    "Database connection timeout",
    "Failed to authenticate user",
    "Null pointer exception",
    "Out of memory error",
    "Service unavailable",
    "Request timeout after 30s",
    "Invalid input parameter",
    "Permission denied",
    "File not found: {file}",
    "Network connection failed",
]


def generate_log_line(timestamp: datetime, level: str = None) -> str:
    """Generate a single log line"""
    if level is None:
        level = random.choice(LOG_LEVELS)
    
    if level in ["ERROR", "CRITICAL"]:
        message = random.choice(ERROR_MESSAGES)
    else:
        message = random.choice(LOG_MESSAGES)
    
    # Add some variety
    message = message.format(
        time=random.randint(10, 500),
        key=f"cache_{random.randint(1000, 9999)}",
        ip=f"192.168.1.{random.randint(1, 255)}",
        file=f"/path/to/file_{random.randint(1, 100)}.txt"
    )
    
    return f"{timestamp.strftime('%Y-%m-%d %H:%M:%S')} {level:8} {message}\n"


def generate_sample_logs(
    output_path: str = "./logs/sample.log",
    num_lines: int = 1000,
    start_time: datetime = None
):
    """Generate sample log file"""
    if start_time is None:
        start_time = datetime.utcnow() - timedelta(hours=24)
    
    # Create logs directory
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w') as f:
        current_time = start_time
        
        for _ in range(num_lines):
            # Random time increment (0-60 seconds)
            current_time += timedelta(seconds=random.randint(0, 60))
            
            # Generate log line
            line = generate_log_line(current_time)
            f.write(line)
    
    print(f"Generated {num_lines} log lines in {output_path}")


def generate_anomalous_logs(
    output_path: str = "./logs/anomaly.log",
    num_lines: int = 100
):
    """Generate logs with intentional anomalies"""
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w') as f:
        current_time = datetime.utcnow()
        
        for i in range(num_lines):
            current_time += timedelta(seconds=random.randint(1, 10))
            
            # Every 10th line is an anomaly
            if i % 10 == 0:
                level = random.choice(["ERROR", "CRITICAL"])
                line = generate_log_line(current_time, level)
            else:
                line = generate_log_line(current_time, "INFO")
            
            f.write(line)
    
    print(f"Generated {num_lines} logs with anomalies in {output_path}")


if __name__ == "__main__":
    # Generate sample logs
    generate_sample_logs(num_lines=1000)
    generate_anomalous_logs(num_lines=200)
    
    print("\nSample logs generated successfully!")
    print("You can now run the log aggregator to process these logs.")
