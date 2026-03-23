"""Configuration management for blockchain infrastructure SRE toolkit."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class NodeConfig:
    """Configuration for a blockchain node."""
    name: str
    node_type: str  # "ethereum", "bitcoin", "solana"
    rpc_url: str
    health_check_interval: int = 30  # seconds
    max_block_lag: int = 10
    min_peer_count: int = 5
    max_memory_percent: float = 85.0
    labels: Dict[str, str] = field(default_factory=dict)


@dataclass
class PagerDutyConfig:
    """PagerDuty integration configuration."""
    api_url: str = "https://events.pagerduty.com/v2/enqueue"
    routing_key: str = ""
    cooldown_seconds: int = 300  # 5 min cooldown between duplicate alerts
    enabled: bool = True


@dataclass
class MonitorConfig:
    """Overall monitoring configuration."""
    nodes: List[NodeConfig] = field(default_factory=list)
    pagerduty: PagerDutyConfig = field(default_factory=PagerDutyConfig)
    metrics_port: int = 9100
    log_level: str = "INFO"


# Default thresholds per node type
NODE_THRESHOLDS = {
    "ethereum": {
        "max_block_lag": 5,
        "min_peer_count": 10,
        "max_memory_percent": 80.0,
        "sync_tolerance_seconds": 120,
    },
    "bitcoin": {
        "max_block_lag": 3,
        "min_peer_count": 8,
        "max_memory_percent": 75.0,
        "sync_tolerance_seconds": 600,
    },
    "solana": {
        "max_block_lag": 50,
        "min_peer_count": 20,
        "max_memory_percent": 85.0,
        "sync_tolerance_seconds": 30,
    },
}


# Severity levels
SEVERITY_CRITICAL = "critical"
SEVERITY_HIGH = "high"
SEVERITY_MEDIUM = "medium"
SEVERITY_LOW = "low"

SEVERITY_ORDER = {
    SEVERITY_CRITICAL: 4,
    SEVERITY_HIGH: 3,
    SEVERITY_MEDIUM: 2,
    SEVERITY_LOW: 1,
}
