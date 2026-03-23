"""Tests for blockchain node monitor."""
import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.config import NodeConfig, SEVERITY_CRITICAL, SEVERITY_HIGH, SEVERITY_MEDIUM, SEVERITY_LOW
from src.node_monitor import BlockchainNodeMonitor, NodeMetrics, Alert


@pytest.fixture
def monitor():
    """Create a monitor with test nodes."""
    m = BlockchainNodeMonitor()
    m.add_node(NodeConfig(
        name="eth-validator-1",
        node_type="ethereum",
        rpc_url="http://localhost:8545",
        max_block_lag=5,
        min_peer_count=10,
    ))
    m.add_node(NodeConfig(
        name="btc-node-1",
        node_type="bitcoin",
        rpc_url="http://localhost:8332",
        max_block_lag=3,
        min_peer_count=8,
    ))
    return m


class TestNodeMonitorSetup:
    def test_add_node(self, monitor):
        assert "eth-validator-1" in monitor.nodes
        assert "btc-node-1" in monitor.nodes
        assert len(monitor.nodes) == 2

    def test_remove_node(self, monitor):
        assert monitor.remove_node("eth-validator-1")
        assert "eth-validator-1" not in monitor.nodes
        assert len(monitor.nodes) == 1

    def test_remove_nonexistent_node(self, monitor):
        assert not monitor.remove_node("nonexistent")


class TestNodeMetrics:
    def test_block_lag_calculation(self):
        m = NodeMetrics(node_name="test", node_type="ethereum",
                        block_height=100, network_block_height=110)
        assert m.block_lag == 10

    def test_block_lag_zero_when_caught_up(self):
        m = NodeMetrics(node_name="test", node_type="ethereum",
                        block_height=100, network_block_height=100)
        assert m.block_lag == 0

    def test_block_lag_no_negative(self):
        m = NodeMetrics(node_name="test", node_type="ethereum",
                        block_height=110, network_block_height=100)
        assert m.block_lag == 0

    def test_sync_percentage(self):
        m = NodeMetrics(node_name="test", node_type="ethereum",
                        block_height=50, network_block_height=100)
        assert m.sync_percentage == 50.0

    def test_sync_percentage_zero_network(self):
        m = NodeMetrics(node_name="test", node_type="ethereum",
                        block_height=50, network_block_height=0)
        assert m.sync_percentage == 0.0


class TestHealthEvaluation:
    def test_healthy_node_no_alerts(self, monitor):
        metrics = NodeMetrics(
            node_name="eth-validator-1",
            node_type="ethereum",
            block_height=1000,
            network_block_height=1000,
            peer_count=25,
            memory_percent=50.0,
        )
        alerts = monitor.record_metrics(metrics)
        assert len(alerts) == 0
        assert metrics.healthy

    def test_critical_block_lag(self, monitor):
        metrics = NodeMetrics(
            node_name="eth-validator-1",
            node_type="ethereum",
            block_height=900,
            network_block_height=1000,
            peer_count=25,
            memory_percent=50.0,
        )
        alerts = monitor.record_metrics(metrics)
        # block_lag=100, threshold=5, so critical (>2x threshold)
        assert any(a.severity == SEVERITY_CRITICAL for a in alerts)
        assert not metrics.healthy

    def test_high_block_lag(self, monitor):
        metrics = NodeMetrics(
            node_name="eth-validator-1",
            node_type="ethereum",
            block_height=994,
            network_block_height=1000,
            peer_count=25,
            memory_percent=50.0,
        )
        alerts = monitor.record_metrics(metrics)
        # block_lag=6, threshold=5, so high (>threshold but <2x)
        assert any(a.severity == SEVERITY_HIGH for a in alerts)

    def test_zero_peers_critical(self, monitor):
        metrics = NodeMetrics(
            node_name="eth-validator-1",
            node_type="ethereum",
            block_height=1000,
            network_block_height=1000,
            peer_count=0,
            memory_percent=50.0,
        )
        alerts = monitor.record_metrics(metrics)
        assert any(a.severity == SEVERITY_CRITICAL for a in alerts)
        assert not metrics.healthy

    def test_low_peers_medium(self, monitor):
        metrics = NodeMetrics(
            node_name="eth-validator-1",
            node_type="ethereum",
            block_height=1000,
            network_block_height=1000,
            peer_count=5,
            memory_percent=50.0,
        )
        alerts = monitor.record_metrics(metrics)
        assert any(a.severity == SEVERITY_MEDIUM for a in alerts)

    def test_critical_memory(self, monitor):
        metrics = NodeMetrics(
            node_name="eth-validator-1",
            node_type="ethereum",
            block_height=1000,
            network_block_height=1000,
            peer_count=25,
            memory_percent=96.0,
        )
        alerts = monitor.record_metrics(metrics)
        assert any(a.severity == SEVERITY_CRITICAL for a in alerts)

    def test_high_memory(self, monitor):
        metrics = NodeMetrics(
            node_name="eth-validator-1",
            node_type="ethereum",
            block_height=1000,
            network_block_height=1000,
            peer_count=25,
            memory_percent=90.0,
        )
        alerts = monitor.record_metrics(metrics)
        assert any(a.severity == SEVERITY_HIGH for a in alerts)

    def test_node_error_critical(self, monitor):
        metrics = NodeMetrics(
            node_name="eth-validator-1",
            node_type="ethereum",
            error="Connection refused",
        )
        alerts = monitor.record_metrics(metrics)
        assert len(alerts) == 1
        assert alerts[0].severity == SEVERITY_CRITICAL

    def test_unknown_node_raises(self, monitor):
        metrics = NodeMetrics(node_name="unknown", node_type="ethereum")
        with pytest.raises(ValueError):
            monitor.record_metrics(metrics)


class TestMonitorQueries:
    def test_get_node_status(self, monitor):
        metrics = NodeMetrics(
            node_name="eth-validator-1", node_type="ethereum",
            block_height=1000, network_block_height=1000,
            peer_count=25, memory_percent=50.0,
        )
        monitor.record_metrics(metrics)
        status = monitor.get_node_status("eth-validator-1")
        assert status is not None
        assert status.block_height == 1000

    def test_get_all_statuses(self, monitor):
        statuses = monitor.get_all_statuses()
        assert "eth-validator-1" in statuses
        assert "btc-node-1" in statuses

    def test_get_unhealthy_nodes(self, monitor):
        metrics = NodeMetrics(
            node_name="eth-validator-1", node_type="ethereum",
            error="Connection refused",
        )
        monitor.record_metrics(metrics)
        unhealthy = monitor.get_unhealthy_nodes()
        assert "eth-validator-1" in unhealthy

    def test_resolve_alerts(self, monitor):
        metrics = NodeMetrics(
            node_name="eth-validator-1", node_type="ethereum",
            error="Connection refused",
        )
        monitor.record_metrics(metrics)
        assert len(monitor.get_active_alerts()) > 0
        count = monitor.resolve_alerts("eth-validator-1")
        assert count > 0
        assert len(monitor.get_active_alerts()) == 0

    def test_metrics_summary(self, monitor):
        metrics = NodeMetrics(
            node_name="eth-validator-1", node_type="ethereum",
            block_height=1000, network_block_height=1000,
            peer_count=25, memory_percent=50.0,
        )
        monitor.record_metrics(metrics)
        summary = monitor.get_metrics_summary()
        assert summary["total_nodes"] == 2
        assert summary["healthy_nodes"] == 1
