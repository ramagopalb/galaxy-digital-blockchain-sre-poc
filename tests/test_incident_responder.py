"""Tests for incident responder module."""
import pytest
import time
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.config import PagerDutyConfig, SEVERITY_CRITICAL, SEVERITY_HIGH, SEVERITY_MEDIUM, SEVERITY_LOW
from src.incident_responder import IncidentResponder, IncidentAction


@pytest.fixture
def responder():
    config = PagerDutyConfig(
        routing_key="test-key",
        cooldown_seconds=1,  # Short cooldown for tests
    )
    r = IncidentResponder(pagerduty_config=config)
    r.register_action("restart_node", "Restart the blockchain node",
                       action_fn=lambda name: None, cooldown_seconds=1)
    r.register_action("reconnect_peers", "Reconnect to peers",
                       action_fn=lambda name: None, cooldown_seconds=1)
    r.register_action("clear_cache", "Clear node cache",
                       action_fn=lambda name: None, cooldown_seconds=1)
    return r


class TestIncidentCreation:
    def test_create_incident(self, responder):
        incident = responder.create_incident(
            node_name="eth-1",
            severity=SEVERITY_CRITICAL,
            title="Node unreachable",
            description="Connection refused",
        )
        assert incident.id == "INC-0001"
        assert incident.node_name == "eth-1"
        assert incident.severity == SEVERITY_CRITICAL
        assert not incident.is_resolved

    def test_sequential_ids(self, responder):
        i1 = responder.create_incident("eth-1", SEVERITY_HIGH, "Alert 1", "Desc 1")
        i2 = responder.create_incident("eth-1", SEVERITY_MEDIUM, "Alert 2", "Desc 2")
        assert i1.id == "INC-0001"
        assert i2.id == "INC-0002"

    def test_incident_duration(self, responder):
        incident = responder.create_incident("eth-1", SEVERITY_HIGH, "Test", "Test")
        assert incident.duration_seconds >= 0


class TestPagerDutyIntegration:
    def test_critical_sends_pagerduty(self, responder):
        responder.create_incident("eth-1", SEVERITY_CRITICAL, "Critical alert", "Desc")
        assert len(responder._pagerduty_payloads) == 1

    def test_high_sends_pagerduty(self, responder):
        responder.create_incident("eth-1", SEVERITY_HIGH, "High alert", "Desc")
        assert len(responder._pagerduty_payloads) == 1

    def test_medium_no_pagerduty(self, responder):
        responder.create_incident("eth-1", SEVERITY_MEDIUM, "Medium alert", "Desc")
        assert len(responder._pagerduty_payloads) == 0

    def test_low_no_pagerduty(self, responder):
        responder.create_incident("eth-1", SEVERITY_LOW, "Low alert", "Desc")
        assert len(responder._pagerduty_payloads) == 0

    def test_pagerduty_payload_format(self, responder):
        responder.create_incident("eth-1", SEVERITY_CRITICAL, "Node down", "Connection lost")
        payload = responder._pagerduty_payloads[0]
        assert payload["routing_key"] == "test-key"
        assert payload["event_action"] == "trigger"
        assert "CRITICAL" in payload["payload"]["summary"]

    def test_cooldown_prevents_duplicate(self, responder):
        responder.config.cooldown_seconds = 9999
        responder.create_incident("eth-1", SEVERITY_CRITICAL, "Same alert", "Desc")
        responder.create_incident("eth-1", SEVERITY_CRITICAL, "Same alert", "Desc")
        assert len(responder._pagerduty_payloads) == 1


class TestIncidentResolution:
    def test_resolve_incident(self, responder):
        incident = responder.create_incident("eth-1", SEVERITY_HIGH, "Test", "Desc")
        assert responder.resolve_incident(incident.id)
        assert incident.is_resolved
        assert incident.resolved_at is not None

    def test_resolve_already_resolved(self, responder):
        incident = responder.create_incident("eth-1", SEVERITY_HIGH, "Test", "Desc")
        responder.resolve_incident(incident.id)
        assert not responder.resolve_incident(incident.id)

    def test_resolve_nonexistent(self, responder):
        assert not responder.resolve_incident("INC-9999")

    def test_active_incidents(self, responder):
        i1 = responder.create_incident("eth-1", SEVERITY_HIGH, "Alert 1", "Desc")
        i2 = responder.create_incident("eth-2", SEVERITY_MEDIUM, "Alert 2", "Desc")
        assert len(responder.get_active_incidents()) == 2
        responder.resolve_incident(i1.id)
        assert len(responder.get_active_incidents()) == 1


class TestRemediationActions:
    def test_execute_action(self, responder):
        incident = responder.create_incident("eth-1", SEVERITY_CRITICAL, "Test", "Desc")
        assert responder.execute_action(incident.id, "restart_node")
        assert "restart_node" in incident.actions_taken

    def test_execute_unknown_action(self, responder):
        incident = responder.create_incident("eth-1", SEVERITY_CRITICAL, "Test", "Desc")
        assert not responder.execute_action(incident.id, "nonexistent_action")

    def test_action_cooldown(self, responder):
        responder._actions["restart_node"].cooldown_seconds = 9999
        incident = responder.create_incident("eth-1", SEVERITY_CRITICAL, "Test", "Desc")
        assert responder.execute_action(incident.id, "restart_node")
        assert not responder.execute_action(incident.id, "restart_node")

    def test_auto_remediate_critical(self, responder):
        incident = responder.create_incident("eth-1", SEVERITY_CRITICAL, "Test", "Desc")
        executed = responder.auto_remediate(incident)
        assert "restart_node" in executed
        assert "clear_cache" in executed
        assert "reconnect_peers" in executed

    def test_auto_remediate_high(self, responder):
        incident = responder.create_incident("eth-1", SEVERITY_HIGH, "Test", "Desc")
        executed = responder.auto_remediate(incident)
        assert "reconnect_peers" in executed
        assert "restart_node" not in executed


class TestIncidentQueries:
    def test_get_incident(self, responder):
        incident = responder.create_incident("eth-1", SEVERITY_HIGH, "Test", "Desc")
        retrieved = responder.get_incident(incident.id)
        assert retrieved is not None
        assert retrieved.id == incident.id

    def test_get_incidents_for_node(self, responder):
        responder.create_incident("eth-1", SEVERITY_HIGH, "Alert 1", "Desc")
        responder.create_incident("eth-2", SEVERITY_MEDIUM, "Alert 2", "Desc")
        responder.create_incident("eth-1", SEVERITY_LOW, "Alert 3", "Desc")
        node_incidents = responder.get_incidents_for_node("eth-1")
        assert len(node_incidents) == 2

    def test_incident_stats(self, responder):
        responder.create_incident("eth-1", SEVERITY_CRITICAL, "Alert 1", "Desc")
        i2 = responder.create_incident("eth-2", SEVERITY_MEDIUM, "Alert 2", "Desc")
        responder.resolve_incident(i2.id)
        stats = responder.get_incident_stats()
        assert stats["total_incidents"] == 2
        assert stats["active_incidents"] == 1
        assert stats["resolved_incidents"] == 1
        assert stats["pagerduty_alerts_sent"] == 1
