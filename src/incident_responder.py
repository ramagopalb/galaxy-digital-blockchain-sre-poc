"""Automated incident response with PagerDuty webhooks and self-healing actions.

Handles alert routing, severity classification, cooldown management,
and automated remediation actions for blockchain node incidents.
"""

import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

from .config import PagerDutyConfig, SEVERITY_CRITICAL, SEVERITY_HIGH, SEVERITY_ORDER


@dataclass
class IncidentAction:
    """A remediation action to execute for an incident."""
    name: str
    description: str
    action_fn: Optional[Callable] = None
    cooldown_seconds: int = 300
    last_executed: float = 0.0
    execution_count: int = 0

    @property
    def can_execute(self) -> bool:
        """Check if cooldown has elapsed."""
        return (time.time() - self.last_executed) >= self.cooldown_seconds


@dataclass
class Incident:
    """An incident tracked by the responder."""
    id: str
    node_name: str
    severity: str
    title: str
    description: str
    created_at: float = field(default_factory=time.time)
    resolved_at: Optional[float] = None
    pagerduty_sent: bool = False
    actions_taken: List[str] = field(default_factory=list)

    @property
    def is_resolved(self) -> bool:
        return self.resolved_at is not None

    @property
    def duration_seconds(self) -> float:
        end = self.resolved_at or time.time()
        return end - self.created_at


class IncidentResponder:
    """Automated incident response for blockchain infrastructure.

    Manages incidents, sends PagerDuty alerts, executes remediation
    actions, and tracks incident lifecycle.
    """

    def __init__(self, pagerduty_config: Optional[PagerDutyConfig] = None):
        self.config = pagerduty_config or PagerDutyConfig()
        self._incidents: Dict[str, Incident] = {}
        self._actions: Dict[str, IncidentAction] = {}
        self._alert_cooldowns: Dict[str, float] = {}
        self._incident_counter = 0
        self._pagerduty_payloads: List[Dict] = []  # For testing

    def register_action(self, name: str, description: str,
                        action_fn: Optional[Callable] = None,
                        cooldown_seconds: int = 300) -> None:
        """Register a remediation action."""
        self._actions[name] = IncidentAction(
            name=name,
            description=description,
            action_fn=action_fn,
            cooldown_seconds=cooldown_seconds,
        )

    def create_incident(self, node_name: str, severity: str,
                        title: str, description: str) -> Incident:
        """Create a new incident and trigger appropriate response."""
        self._incident_counter += 1
        incident_id = f"INC-{self._incident_counter:04d}"

        incident = Incident(
            id=incident_id,
            node_name=node_name,
            severity=severity,
            title=title,
            description=description,
        )
        self._incidents[incident_id] = incident

        # Send PagerDuty alert for critical/high severity
        if SEVERITY_ORDER.get(severity, 0) >= SEVERITY_ORDER[SEVERITY_HIGH]:
            self._send_pagerduty_alert(incident)

        return incident

    def _send_pagerduty_alert(self, incident: Incident) -> bool:
        """Send an alert to PagerDuty (or simulate for testing)."""
        # Check cooldown
        cooldown_key = f"{incident.node_name}:{incident.title}"
        last_sent = self._alert_cooldowns.get(cooldown_key, 0)
        if (time.time() - last_sent) < self.config.cooldown_seconds:
            return False

        payload = {
            "routing_key": self.config.routing_key,
            "event_action": "trigger",
            "payload": {
                "summary": f"[{incident.severity.upper()}] {incident.title}",
                "severity": incident.severity,
                "source": incident.node_name,
                "component": "blockchain-infrastructure",
                "custom_details": {
                    "description": incident.description,
                    "incident_id": incident.id,
                },
            },
        }

        self._pagerduty_payloads.append(payload)
        self._alert_cooldowns[cooldown_key] = time.time()
        incident.pagerduty_sent = True
        return True

    def execute_action(self, incident_id: str, action_name: str) -> bool:
        """Execute a remediation action for an incident."""
        incident = self._incidents.get(incident_id)
        action = self._actions.get(action_name)

        if not incident or not action:
            return False

        if not action.can_execute:
            return False

        # Execute the action
        if action.action_fn:
            try:
                action.action_fn(incident.node_name)
            except Exception:
                return False

        action.last_executed = time.time()
        action.execution_count += 1
        incident.actions_taken.append(action_name)
        return True

    def resolve_incident(self, incident_id: str) -> bool:
        """Mark an incident as resolved."""
        incident = self._incidents.get(incident_id)
        if not incident or incident.is_resolved:
            return False

        incident.resolved_at = time.time()
        return True

    def get_incident(self, incident_id: str) -> Optional[Incident]:
        """Get an incident by ID."""
        return self._incidents.get(incident_id)

    def get_active_incidents(self) -> List[Incident]:
        """Get all unresolved incidents."""
        return [i for i in self._incidents.values() if not i.is_resolved]

    def get_incidents_for_node(self, node_name: str) -> List[Incident]:
        """Get all incidents for a specific node."""
        return [i for i in self._incidents.values() if i.node_name == node_name]

    def get_incident_stats(self) -> Dict:
        """Get incident statistics summary."""
        all_incidents = list(self._incidents.values())
        active = [i for i in all_incidents if not i.is_resolved]
        resolved = [i for i in all_incidents if i.is_resolved]

        severity_counts = {}
        for incident in active:
            severity_counts[incident.severity] = severity_counts.get(incident.severity, 0) + 1

        avg_resolution_time = 0.0
        if resolved:
            avg_resolution_time = sum(i.duration_seconds for i in resolved) / len(resolved)

        return {
            "total_incidents": len(all_incidents),
            "active_incidents": len(active),
            "resolved_incidents": len(resolved),
            "severity_breakdown": severity_counts,
            "avg_resolution_time_seconds": round(avg_resolution_time, 2),
            "pagerduty_alerts_sent": len(self._pagerduty_payloads),
        }

    def auto_remediate(self, incident: Incident) -> List[str]:
        """Automatically select and execute remediation actions based on severity.

        Returns list of action names that were executed.
        """
        executed = []

        # Define action priority by severity
        action_map = {
            SEVERITY_CRITICAL: ["restart_node", "clear_cache", "reconnect_peers"],
            SEVERITY_HIGH: ["reconnect_peers", "clear_cache"],
        }

        actions_to_try = action_map.get(incident.severity, [])
        for action_name in actions_to_try:
            if action_name in self._actions:
                if self.execute_action(incident.id, action_name):
                    executed.append(action_name)

        return executed
