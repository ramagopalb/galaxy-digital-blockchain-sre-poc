# Blockchain Infrastructure SRE POC

A proof-of-concept Site Reliability Engineering toolkit for blockchain node infrastructure monitoring, health checking, and automated incident response.

## Overview

This project demonstrates SRE best practices applied to blockchain infrastructure:

- **Node Health Monitoring**: Prometheus-compatible metrics exporter for blockchain nodes (Ethereum, Bitcoin)
- **Automated Health Checks**: Configurable health check framework for validator nodes with sync status tracking
- **Incident Response Automation**: PagerDuty webhook integration with self-healing node recovery actions
- **Infrastructure as Code**: Terraform module templates for deploying blockchain nodes on Kubernetes
- **Grafana Dashboard Config**: Pre-built dashboard JSON for blockchain node observability

## Architecture

```
blockchain-sre-poc/
├── src/
│   ├── node_monitor.py          # Blockchain node health monitor & metrics exporter
│   ├── incident_responder.py    # Automated incident response with PagerDuty webhooks
│   ├── health_checker.py        # Configurable health check framework
│   └── config.py                # Configuration management
├── terraform/
│   ├── main.tf                  # Kubernetes deployment for blockchain nodes
│   ├── variables.tf             # Configurable variables
│   └── outputs.tf               # Terraform outputs
├── dashboards/
│   └── blockchain_nodes.json    # Grafana dashboard configuration
├── tests/
│   ├── test_node_monitor.py     # Tests for node monitoring
│   ├── test_incident_responder.py # Tests for incident response
│   └── test_health_checker.py   # Tests for health checks
├── requirements.txt
└── README.md
```

## Key Features

### Node Health Monitoring
- Tracks block height, peer count, sync status, and mempool size
- Exposes Prometheus-compatible metrics endpoint
- Supports Ethereum (execution + consensus) and Bitcoin node types

### Incident Response
- Automatic severity classification (critical, high, medium, low)
- PagerDuty alert creation via webhook
- Self-healing actions: node restart, peer reconnection, cache clearing
- Cooldown periods to prevent alert storms

### Health Check Framework
- Configurable thresholds per node type
- Multi-dimensional health scoring (sync, peers, block lag, memory)
- Historical health trend tracking

## Tech Stack

- **Language**: Python 3.9+
- **Monitoring**: Prometheus client library, Grafana dashboards
- **Infrastructure**: Terraform, Kubernetes, Helm
- **Incident Management**: PagerDuty webhooks
- **Cloud**: AWS/Azure compatible

## Quick Start

```bash
pip install -r requirements.txt
python -m pytest tests/ -q
```

## Author

Ram Gopal Reddy Basireddy
- GitHub: [ramagopalb](https://github.com/ramagopalb)
- LinkedIn: [ram-ba-29b110261](https://www.linkedin.com/in/ram-ba-29b110261/)
