# Quick Start Guide

## Installation Complete! ✓

Your AI-Driven Log Aggregator is now set up and ready to use.

## Getting Started

### 1. Activate Virtual Environment

```powershell
.\venv\Scripts\Activate
```

### 2. Configure Environment (Optional)

Copy the example environment file and customize:

```powershell
Copy-Item .env.example .env
# Edit .env with your preferred settings
```

### 3. Generate Sample Logs

To test the system, generate some sample log files:

```powershell
python src\utils\log_generator.py
```

This will create sample logs in the `logs/` directory.

### 4. Run the Application

```powershell
python src\main.py
```

The application will start and be available at:
- **API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Metrics**: http://localhost:8000/metrics
- **Prometheus Metrics**: http://localhost:8000/metrics/prometheus

## API Endpoints

### Health Check
```bash
GET http://localhost:8000/health
```

### View Logs
```bash
GET http://localhost:8000/logs?limit=50&level=ERROR
```

### View Detected Patterns
```bash
GET http://localhost:8000/patterns
```

### View Metrics
```bash
GET http://localhost:8000/metrics
```

### View System Stats
```bash
GET http://localhost:8000/stats
```

### View Alerts
```bash
GET http://localhost:8000/alerts
```

## Testing

Run the test suite:

```powershell
pytest tests/ -v
```

Run with coverage:

```powershell
pytest tests/ --cov=src --cov-report=html
```

## Docker Deployment

### Build and Run with Docker Compose

```powershell
docker-compose up -d
```

This will start:
- Log Aggregator
- Prometheus (optional)
- Grafana (optional, accessible at http://localhost:3000)

### Build Docker Image

```powershell
docker build -t log-aggregator .
```

### Run Docker Container

```powershell
docker run -p 8000:8000 -v ${PWD}/logs:/app/logs log-aggregator
```

## Kubernetes Deployment

### Deploy to Kubernetes Cluster

```bash
kubectl apply -f deployment/kubernetes/deployment.yaml
```

### Check Deployment Status

```bash
kubectl get pods -n log-aggregator
kubectl get services -n log-aggregator
```

### View Logs

```bash
kubectl logs -n log-aggregator -l app=log-aggregator -f
```

## AWS Deployment

### Deploy with CloudFormation

```bash
aws cloudformation create-stack \
  --stack-name log-aggregator \
  --template-body file://deployment/aws/cloudformation.yaml \
  --parameters ParameterKey=KeyName,ParameterValue=your-key-name \
  --capabilities CAPABILITY_IAM
```

### Check Stack Status

```bash
aws cloudformation describe-stacks --stack-name log-aggregator
```

## Features Overview

### 1. Log Collection
- **File Collector**: Monitors log files in specified directories
- **API Collector**: Fetches logs from external APIs
- **System Collector**: Collects system metrics (CPU, memory, disk, network)

### 2. AI Pattern Detection
- **Anomaly Detection**: Uses Isolation Forest to detect unusual log patterns
- **Pattern Recognition**: Clusters similar logs using DBSCAN
- **Auto Learning**: Continuously improves detection accuracy

### 3. Real-Time Processing
- **Async Pipeline**: Processes logs with minimal latency
- **Batch Processing**: Efficiently handles high log volumes
- **Queue Management**: Prevents memory overflow with configurable queue size

### 4. Metrics & Monitoring
- **Latency Tracking**: Measures log processing time
- **Completeness**: Tracks percentage of successfully processed logs
- **System Health**: Monitors CPU, memory, and disk usage
- **Prometheus Integration**: Exports metrics in Prometheus format

### 5. Storage
- **SQLite Database**: Stores logs locally (no external dependencies)
- **Efficient Indexing**: Fast queries on timestamp, level, source
- **Automatic Cleanup**: Configurable retention period

## Configuration

### Log Sources

Edit `config/config.yaml` to configure log sources:

```yaml
log_collection:
  sources:
    - type: file
      path: ./logs
      pattern: "*.log"
      recursive: true
    - type: api
      endpoint: http://your-api/logs
      interval: 10
```

### AI Detection Settings

```yaml
ai_detection:
  anomaly_detection:
    threshold: 0.85
    contamination: 0.1
  pattern_recognition:
    min_confidence: 0.75
```

### Metrics Configuration

```yaml
metrics:
  enabled: true
  collection_interval: 60
  tracking:
    latency:
      threshold_ms: 1000
    completeness:
      threshold: 0.95
```

## Monitoring

### View Real-Time Metrics

Access the metrics endpoint to see current system performance:

```powershell
# Using curl
curl http://localhost:8000/metrics

# Using Invoke-WebRequest
Invoke-WebRequest http://localhost:8000/metrics | ConvertFrom-Json
```

### Prometheus + Grafana (Optional)

If you started with docker-compose:

1. Access Grafana at http://localhost:3000
2. Default credentials: admin/admin
3. Add Prometheus as data source: http://prometheus:9090
4. Import dashboard for log aggregator metrics

## Troubleshooting

### Logs Not Being Collected

1. Check log file permissions
2. Verify log directory path in configuration
3. Check collector status via API: GET /stats

### High Memory Usage

1. Reduce `PROCESSING_QUEUE_SIZE` in .env
2. Decrease `BATCH_SIZE`
3. Adjust `WORKER_THREADS`

### Database Issues

1. Check write permissions in `data/` directory
2. Verify `DATABASE_URL` in .env
3. Delete `data/logs.db` to reset database

### API Not Responding

1. Check if port 8000 is available
2. Verify firewall settings
3. Check application logs in `logs/` directory

## Performance Tuning

### For High Log Volume

```yaml
processing:
  queue_size: 50000
  batch_size: 500
  worker_threads: 8
```

### For Low Latency

```yaml
processing:
  queue_size: 1000
  batch_size: 10
  worker_threads: 2
```

### For Resource-Constrained Systems

```yaml
processing:
  queue_size: 5000
  batch_size: 50
  worker_threads: 2

ai_detection:
  enabled: false  # Disable AI temporarily
```

## Security Considerations

1. **Database**: Consider encrypting sensitive log data
2. **API**: Add authentication middleware for production
3. **Network**: Use HTTPS in production environments
4. **Logs**: Sanitize sensitive information before storage

## Support & Documentation

- **API Documentation**: http://localhost:8000/docs (when running)
- **OpenAPI Spec**: http://localhost:8000/openapi.json
- **Health Check**: http://localhost:8000/health

## Next Steps

1. **Customize Log Patterns**: Add your application's log formats
2. **Configure Alerts**: Set up alert rules for critical events
3. **Integrate with Monitoring**: Connect to your existing monitoring stack
4. **Scale Horizontally**: Deploy multiple instances for high availability
5. **Backup Strategy**: Set up automated backups of the database

Enjoy using your AI-Driven Log Aggregator! 🚀
