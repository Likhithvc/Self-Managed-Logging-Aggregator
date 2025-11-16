# AI-Driven Log Aggregator

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

An intelligent, self-managed log monitoring and analysis system that provides cost-effective log aggregation with AI-powered pattern detection and real-time anomaly detection.

## ✨ Features

- **Comprehensive Log Collection**: Aggregates logs from multiple sources (files, APIs, system logs)
- **Real-Time Processing**: Async processing pipeline with minimal latency
- **AI Pattern Detection**: Machine learning-based anomaly detection and pattern recognition
- **Local Storage**: SQL-based storage to avoid external API dependencies
- **Metrics & Monitoring**: Track latency, log completeness, and system health
- **Cloud-Ready**: Deployment configurations for AWS and Kubernetes

## 🏗️ Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│   Log       │────▶│   Processing │────▶│   Storage   │
│  Sources    │     │   Pipeline   │     │   (SQLite)  │
│             │     │  (4 Workers) │     │             │
└─────────────┘     └──────────────┘     └─────────────┘
                           │
                           ▼
                    ┌──────────────┐
                    │  AI Pattern  │
                    │  Detection   │
                    │ IsolationFor.│
                    └──────────────┘
                           │
                           ▼
                    ┌──────────────┐
                    │   Metrics &  │
                    │  Monitoring  │
                    │ (Prometheus) │
                    └──────────────┘
```

### Tech Stack

- **Backend**: FastAPI + Uvicorn (async)
- **Database**: SQLite with async SQLAlchemy
- **AI/ML**: scikit-learn (IsolationForest, DBSCAN, TF-IDF)
- **Metrics**: Prometheus client + custom collectors
- **Logging**: Loguru with daily rotation
- **Deployment**: Docker, Kubernetes, AWS CloudFormation ready

## 📁 Project Structure

```
ai-log-aggregator/
├── src/
│   ├── collectors/        # Log sources (File, System, API)
│   ├── processors/        # Async processing pipeline
│   ├── ai/               # IsolationForest + DBSCAN
│   ├── storage/          # SQLAlchemy models & sessions
│   ├── metrics/          # Prometheus + custom metrics
│   ├── alerts/           # Rule-based alert evaluator
│   ├── api/              # FastAPI endpoints
│   └── core/             # Config & settings
├── config/               # YAML configuration
├── scripts/              # Utility scripts (check endpoints, etc.)
├── deployment/           # Docker, K8s, AWS configs
├── tests/                # Unit tests
├── logs/                 # Runtime logs (gitignored)
├── data/                 # SQLite DB (gitignored)
└── models/               # Trained ML models (gitignored)
```

## 🚀 Getting Started

### Prerequisites

- Python 3.12+ (tested with 3.12 and 3.13)
- pip or uv
- Git

### Installation

1. **Clone the repository**:
   ```bash
   git clone <your-repo-url>
   cd ai-log-aggregator
   ```

2. **Create virtual environment**:
   ```bash
   # Windows
   python -m venv .venv
   
   # Linux/Mac
   python3 -m venv .venv
   ```

3. **Activate virtual environment**:
   ```bash
   # Windows PowerShell
   .venv\Scripts\Activate.ps1
   
   # Windows CMD
   .venv\Scripts\activate.bat
   
   # Linux/Mac
   source .venv/bin/activate
   ```

4. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## 💻 Usage

### Quick Start - VS Code Tasks (Recommended)

Run from **Terminal → Run Task** (or `Ctrl+Shift+P` → "Tasks: Run Task"):
- **Start Server (Persistent)**: Runs server in dedicated panel
- **Ping Health**: Quick health check (`/health`)
- **Check All Endpoints**: Validates `/health`, `/alerts`, `/metrics`
- **Run Server and Check**: Full test cycle (start → validate → stop)

### Manual Commands

#### Option A: Persistent Server (Development)
```bash
# Windows
.venv\Scripts\python.exe -m src.main

# Linux/Mac
.venv/bin/python -m src.main
```

In a separate terminal:
```bash
# Windows
.venv\Scripts\python.exe scripts\check_endpoints.py

# Linux/Mac
.venv/bin/python scripts/check_endpoints.py
```

#### Option B: One-Shot Test
```bash
# Windows
.venv\Scripts\python.exe scripts\run_and_check.py

# Linux/Mac
.venv/bin/python scripts/run_and_check.py
```

### 🌐 API Endpoints

Once the server is running, access:

| Endpoint | Description |
|----------|-------------|
| http://127.0.0.1:8000/docs | Interactive API documentation (Swagger UI) |
| http://127.0.0.1:8000/health | Health check with system counts |
| http://127.0.0.1:8000/alerts | Alert history (active & resolved) |
| http://127.0.0.1:8000/metrics | Metrics in JSON format |
| http://127.0.0.1:8000/metrics/prometheus | Prometheus-compatible metrics |
| http://127.0.0.1:8000/logs | Query collected logs |
| http://127.0.0.1:8000/patterns | Detected anomaly patterns |
| http://127.0.0.1:8000/stats | System & application statistics |

### Run with Docker

```bash
docker build -t log-aggregator .
docker run -p 8000:8000 -v $(pwd)/data:/app/data log-aggregator
```

### Deploy to Kubernetes

```bash
kubectl apply -f deployment/kubernetes/
```

### Deploy to AWS

```bash
# Using AWS CLI and CloudFormation
aws cloudformation create-stack --stack-name log-aggregator \
  --template-body file://deployment/aws/cloudformation.yaml
```

## ⚙️ Configuration

Edit `config/config.yaml` to customize:

```yaml
collectors:
  api_enabled: false  # Enable/disable API log collector

log_collection:
  sources:            # File paths, intervals, patterns
    - type: file
      path: ./logs
      pattern: "*.log"

ai_detection:
  anomaly_detection:
    threshold: 0.85   # Anomaly score threshold (0-1)
    contamination: 0.1

alerts:
  rules:              # Custom alert conditions
    - name: high_latency
      condition: "latency > 1000"
      severity: warning
```

## 🧩 Components

| Component | Technology | Description |
|-----------|------------|-------------|
| **Collectors** | asyncio | FileCollector, SystemCollector (API optional) |
| **Pipeline** | asyncio + SQLAlchemy | 4 async workers, batch persistence |
| **AI Detector** | scikit-learn | IsolationForest + DBSCAN clustering |
| **Metrics** | Prometheus client | System & app metrics with persistence |
| **Alerts** | Custom evaluator | Rule-based with 10-min deduplication |
| **API** | FastAPI + Uvicorn | Async REST API with auto-docs |

## Scripts

- `scripts/check_endpoints.py`: Validate endpoints against running server
- `scripts/run_and_check.py`: Automated test (start → validate → stop)

## Development Notes

- **Database**: SQLite at `data/logs.db`
- **AI Models**: Saved in `models/isolation_forest.pkl`
- **Logs**: Daily rotation in `logs/` directory
- **Port**: Default `8000` (configurable in `config.yaml` or `.env`)

## Troubleshooting

- **Port already in use**: Stop existing process or change `PORT` setting
- **ModuleNotFoundError**: Activate venv and `pip install -r requirements.txt`
- **Server exits unexpectedly**: Use dedicated terminal; avoid running commands in the same terminal as the server

## Metrics

The system tracks:
- **Latency**: Log ingestion to processing time
- **Completeness**: Percentage of logs successfully collected
- **Pattern Detection**: Number of anomalies detected
- **System Health**: CPU, memory, and storage metrics

Access metrics dashboard at: `http://localhost:8000/metrics`

## 🧪 Testing

```bash
# Run all tests
pytest tests/ -v

# With coverage
pytest tests/ --cov=src --cov-report=html

# Run specific test
pytest tests/test_collectors.py -v
```

## 🤝 Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Built with [FastAPI](https://fastapi.tiangolo.com/)
- AI detection powered by [scikit-learn](https://scikit-learn.org/)
- Metrics via [Prometheus](https://prometheus.io/)

## 📧 Contact

For questions or support, please open an issue on GitHub.

---

**Happy Logging!** 🚀
