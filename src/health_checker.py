"""Configurable health check framework for blockchain validator nodes.

Provides multi-dimensional health scoring with configurable thresholds
and historical trend tracking.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional
import time

from .config import NODE_THRESHOLDS


@dataclass
class HealthScore:
    """Multi-dimensional health score for a node."""
    node_name: str
    overall: float = 100.0  # 0-100
    sync_score: float = 100.0
    peer_score: float = 100.0
    block_lag_score: float = 100.0
    memory_score: float = 100.0
    timestamp: float = field(default_factory=time.time)

    @property
    def status(self) -> str:
        """Human-readable status based on overall score."""
        if self.overall >= 90:
            return "healthy"
        elif self.overall >= 70:
            return "degraded"
        elif self.overall >= 50:
            return "warning"
        else:
            return "critical"


class HealthChecker:
    """Multi-dimensional health checker for blockchain nodes.

    Evaluates node health across multiple dimensions (sync, peers,
    block lag, memory) and maintains historical scores for trend analysis.
    """

    def __init__(self, max_history: int = 50):
        self._history: Dict[str, List[HealthScore]] = {}
        self._max_history = max_history
        self._custom_thresholds: Dict[str, Dict] = {}

    def set_thresholds(self, node_name: str, thresholds: Dict) -> None:
        """Set custom thresholds for a specific node."""
        self._custom_thresholds[node_name] = thresholds

    def get_thresholds(self, node_name: str, node_type: str = "ethereum") -> Dict:
        """Get effective thresholds for a node (custom or defaults)."""
        if node_name in self._custom_thresholds:
            base = NODE_THRESHOLDS.get(node_type, NODE_THRESHOLDS["ethereum"]).copy()
            base.update(self._custom_thresholds[node_name])
            return base
        return NODE_THRESHOLDS.get(node_type, NODE_THRESHOLDS["ethereum"]).copy()

    def evaluate(
        self,
        node_name: str,
        node_type: str = "ethereum",
        block_height: int = 0,
        network_block_height: int = 0,
        peer_count: int = 0,
        is_syncing: bool = False,
        memory_percent: float = 0.0,
    ) -> HealthScore:
        """Evaluate node health and return a multi-dimensional score."""
        thresholds = self.get_thresholds(node_name, node_type)
        score = HealthScore(node_name=node_name)

        # Sync score
        if is_syncing:
            score.sync_score = 60.0
        elif network_block_height > 0:
            sync_pct = (block_height / network_block_height) * 100
            score.sync_score = min(100.0, sync_pct)
        else:
            score.sync_score = 100.0

        # Peer score
        min_peers = thresholds.get("min_peer_count", 10)
        if peer_count == 0:
            score.peer_score = 0.0
        elif peer_count >= min_peers:
            score.peer_score = 100.0
        else:
            score.peer_score = (peer_count / min_peers) * 100

        # Block lag score
        max_lag = thresholds.get("max_block_lag", 5)
        block_lag = max(0, network_block_height - block_height)
        if block_lag == 0:
            score.block_lag_score = 100.0
        elif block_lag <= max_lag:
            score.block_lag_score = 100.0 - (block_lag / max_lag) * 30
        elif block_lag <= max_lag * 2:
            score.block_lag_score = 50.0 - ((block_lag - max_lag) / max_lag) * 30
        else:
            score.block_lag_score = max(0.0, 20.0 - (block_lag - max_lag * 2) * 2)

        # Memory score
        max_mem = thresholds.get("max_memory_percent", 80.0)
        if memory_percent <= max_mem * 0.8:
            score.memory_score = 100.0
        elif memory_percent <= max_mem:
            score.memory_score = 80.0 + (max_mem - memory_percent) / (max_mem * 0.2) * 20
        elif memory_percent <= 95:
            score.memory_score = 30.0 + (95 - memory_percent) / (95 - max_mem) * 50
        else:
            score.memory_score = max(0.0, 30.0 - (memory_percent - 95) * 6)

        # Overall score (weighted average)
        score.overall = (
            score.sync_score * 0.30
            + score.peer_score * 0.25
            + score.block_lag_score * 0.25
            + score.memory_score * 0.20
        )

        # Store in history
        if node_name not in self._history:
            self._history[node_name] = []
        self._history[node_name].append(score)
        if len(self._history[node_name]) > self._max_history:
            self._history[node_name] = self._history[node_name][-self._max_history:]

        return score

    def get_history(self, node_name: str) -> List[HealthScore]:
        """Get health score history for a node."""
        return self._history.get(node_name, [])

    def get_trend(self, node_name: str, window: int = 5) -> Optional[str]:
        """Determine health trend over recent checks.

        Returns: 'improving', 'stable', 'degrading', or None if not enough data.
        """
        history = self._history.get(node_name, [])
        if len(history) < window:
            return None

        recent = history[-window:]
        scores = [s.overall for s in recent]

        # Calculate trend using simple linear regression direction
        avg_early = sum(scores[: window // 2]) / (window // 2)
        avg_late = sum(scores[window // 2:]) / (window - window // 2)

        diff = avg_late - avg_early
        if diff > 5:
            return "improving"
        elif diff < -5:
            return "degrading"
        else:
            return "stable"

    def get_latest_score(self, node_name: str) -> Optional[HealthScore]:
        """Get the most recent health score for a node."""
        history = self._history.get(node_name, [])
        return history[-1] if history else None
