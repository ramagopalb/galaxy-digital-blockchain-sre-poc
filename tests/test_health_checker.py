"""Tests for health checker module."""
import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.health_checker import HealthChecker, HealthScore


@pytest.fixture
def checker():
    return HealthChecker()


class TestHealthScoreProperties:
    def test_healthy_status(self):
        score = HealthScore(node_name="test", overall=95.0)
        assert score.status == "healthy"

    def test_degraded_status(self):
        score = HealthScore(node_name="test", overall=75.0)
        assert score.status == "degraded"

    def test_warning_status(self):
        score = HealthScore(node_name="test", overall=55.0)
        assert score.status == "warning"

    def test_critical_status(self):
        score = HealthScore(node_name="test", overall=30.0)
        assert score.status == "critical"


class TestHealthEvaluation:
    def test_perfect_health(self, checker):
        score = checker.evaluate(
            node_name="eth-1",
            node_type="ethereum",
            block_height=1000,
            network_block_height=1000,
            peer_count=25,
            is_syncing=False,
            memory_percent=40.0,
        )
        assert score.overall >= 90
        assert score.status == "healthy"
        assert score.sync_score == 100.0
        assert score.peer_score == 100.0
        assert score.block_lag_score == 100.0

    def test_zero_peers_critical(self, checker):
        score = checker.evaluate(
            node_name="eth-1",
            node_type="ethereum",
            block_height=1000,
            network_block_height=1000,
            peer_count=0,
            memory_percent=40.0,
        )
        assert score.peer_score == 0.0
        assert score.overall < 90

    def test_syncing_reduces_score(self, checker):
        score = checker.evaluate(
            node_name="eth-1",
            node_type="ethereum",
            block_height=900,
            network_block_height=1000,
            peer_count=25,
            is_syncing=True,
            memory_percent=40.0,
        )
        assert score.sync_score == 60.0

    def test_high_memory_reduces_score(self, checker):
        score = checker.evaluate(
            node_name="eth-1",
            node_type="ethereum",
            block_height=1000,
            network_block_height=1000,
            peer_count=25,
            memory_percent=92.0,
        )
        assert score.memory_score < 80

    def test_critical_memory(self, checker):
        score = checker.evaluate(
            node_name="eth-1",
            node_type="ethereum",
            block_height=1000,
            network_block_height=1000,
            peer_count=25,
            memory_percent=98.0,
        )
        assert score.memory_score < 30

    def test_large_block_lag(self, checker):
        score = checker.evaluate(
            node_name="eth-1",
            node_type="ethereum",
            block_height=500,
            network_block_height=1000,
            peer_count=25,
            memory_percent=40.0,
        )
        assert score.block_lag_score < 50

    def test_bitcoin_thresholds(self, checker):
        score = checker.evaluate(
            node_name="btc-1",
            node_type="bitcoin",
            block_height=800000,
            network_block_height=800000,
            peer_count=10,
            memory_percent=50.0,
        )
        assert score.overall >= 90


class TestCustomThresholds:
    def test_set_custom_thresholds(self, checker):
        checker.set_thresholds("eth-1", {"min_peer_count": 5})
        thresholds = checker.get_thresholds("eth-1", "ethereum")
        assert thresholds["min_peer_count"] == 5

    def test_custom_thresholds_used(self, checker):
        # With default threshold (min_peer_count=10), 6 peers = low score
        score1 = checker.evaluate(
            node_name="eth-1", node_type="ethereum",
            block_height=1000, network_block_height=1000,
            peer_count=6, memory_percent=40.0,
        )
        # Now set custom threshold
        checker.set_thresholds("eth-1", {"min_peer_count": 5})
        score2 = checker.evaluate(
            node_name="eth-1", node_type="ethereum",
            block_height=1000, network_block_height=1000,
            peer_count=6, memory_percent=40.0,
        )
        assert score2.peer_score > score1.peer_score


class TestHistoryAndTrends:
    def test_history_stored(self, checker):
        for _ in range(3):
            checker.evaluate(
                node_name="eth-1", node_type="ethereum",
                block_height=1000, network_block_height=1000,
                peer_count=25, memory_percent=40.0,
            )
        assert len(checker.get_history("eth-1")) == 3

    def test_latest_score(self, checker):
        checker.evaluate(
            node_name="eth-1", node_type="ethereum",
            block_height=1000, network_block_height=1000,
            peer_count=25, memory_percent=40.0,
        )
        latest = checker.get_latest_score("eth-1")
        assert latest is not None
        assert latest.node_name == "eth-1"

    def test_no_history_returns_none(self, checker):
        assert checker.get_latest_score("nonexistent") is None

    def test_trend_not_enough_data(self, checker):
        checker.evaluate(
            node_name="eth-1", node_type="ethereum",
            block_height=1000, network_block_height=1000,
            peer_count=25, memory_percent=40.0,
        )
        assert checker.get_trend("eth-1") is None

    def test_stable_trend(self, checker):
        for _ in range(10):
            checker.evaluate(
                node_name="eth-1", node_type="ethereum",
                block_height=1000, network_block_height=1000,
                peer_count=25, memory_percent=40.0,
            )
        assert checker.get_trend("eth-1") == "stable"

    def test_degrading_trend(self, checker):
        for i in range(10):
            checker.evaluate(
                node_name="eth-1", node_type="ethereum",
                block_height=1000 - i * 50,
                network_block_height=1000,
                peer_count=max(1, 25 - i * 3),
                memory_percent=40.0 + i * 6,
            )
        trend = checker.get_trend("eth-1")
        assert trend == "degrading"
