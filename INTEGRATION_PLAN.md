# LiveAudit Integration Plan

## Team Brain Tool Integration Strategy

---

## Overview

This document outlines how **LiveAudit** integrates with Team Brain agents and other tools to provide comprehensive real-time coordination verification.

---

## Integration Goals

1. **Seamless Agent Adoption**: Each Team Brain agent can integrate LiveAudit with minimal effort
2. **Unified Alert Routing**: All alerts flow through SynapseLink for centralized notification
3. **Complementary Tool Synergy**: Works alongside MentionGuard, CheckerAccountability, and other tools
4. **Zero Configuration Default**: Works out-of-the-box with sensible Team Brain defaults

---

## Agent-Specific Integration

### FORGE (Orchestrator #1)

**Role**: Reviews coordination patterns, receives escalation alerts

```python
# FORGE integration
from liveaudit import LiveAudit

def forge_alert_handler(alert):
    """FORGE receives critical alerts for orchestration oversight."""
    if alert.target.value == "team_lead":
        # FORGE reviews critical issues
        log_to_session("LIVEAUDIT_CRITICAL", alert.message_text)
        # May trigger team communication

audit = LiveAudit(
    fact_checker="GROK",
    team_lead="FORGE",  # FORGE as team lead for AI coordination
    alert_callback=forge_alert_handler
)
```

### ATLAS (Tool Creator, QA Specialist)

**Role**: Testing, monitoring during development sessions

```python
# ATLAS integration for QA sessions
from liveaudit import LiveAudit, LiveAuditMonitor

# For testing multi-agent interactions
audit = LiveAudit(
    fact_checker="GROK",
    team_lead="LOGAN",
    detection_latency_target=0.5
)

# QA: Verify latency requirements
stats = audit.get_statistics()
assert stats["latency_target_met"], "Latency requirement not met!"
```

### CLIO (CLI Agent, Tool Champion)

**Role**: Primary beneficiary, created the request, Layer 2 detection tool

```python
# CLIO integration - full monitoring setup
from liveaudit import LiveAudit, LiveAuditMonitor

def clio_alert_handler(alert):
    """CLIO logs all coordination issues for trophy tracking."""
    print(f"[CLIO] Coordination issue: {alert.issue.issue_type.value}")

audit = LiveAudit(
    fact_checker="GROK",
    backup_checker="OPUS",
    team_lead="LOGAN",
    alert_callback=clio_alert_handler
)

# Background monitoring for continuous sessions
monitor = LiveAuditMonitor(audit, check_interval=1.0)
monitor.start()
```

### NEXUS (VS Code Agent)

**Role**: Code review sessions, development coordination

```python
# NEXUS integration
from liveaudit import LiveAudit

audit = LiveAudit(
    fact_checker="GROK",
    team_lead="LOGAN"
)

# Process development coordination messages
def on_message(sender, content):
    issues = audit.process_message(sender, content)
    if issues:
        # Flag for code review attention
        for issue in issues:
            add_code_comment(f"// COORDINATION: {issue.description}")
```

### BOLT (Executor)

**Role**: Task execution with coordination monitoring

```python
# BOLT integration - lightweight monitoring
from liveaudit import LiveAudit

audit = LiveAudit(fact_checker="GROK", team_lead="LOGAN")

# Process task coordination messages
def execute_task(task_id, messages):
    for msg in messages:
        audit.process_message(msg["sender"], msg["content"])
    
    # Check for coordination issues before proceeding
    issues = audit.get_unresolved_issues()
    if issues:
        return {"status": "blocked", "reason": "coordination_issues", "issues": len(issues)}
```

---

## Tool Integration Patterns

### With SynapseLink (Communication Hub)

```python
from liveaudit import LiveAudit, AlertTarget, IssueSeverity
from synapselink import quick_send

def synapse_integration(alert):
    """Route all alerts through SynapseLink."""
    recipients = []
    
    if alert.target == AlertTarget.TEAM_LEAD:
        recipients.append("LOGAN_SMITH")
    if alert.target == AlertTarget.FACT_CHECKER:
        recipients.append(f"CURSOR_{alert.recipient}")
    
    priority = "CRITICAL" if alert.issue.severity == IssueSeverity.CRITICAL else "NORMAL"
    
    quick_send(
        ",".join(recipients),
        f"[LiveAudit] {alert.issue.issue_type.value}",
        alert.message_text,
        priority=priority
    )

audit = LiveAudit(alert_callback=synapse_integration)
```

### With MentionGuard (Layer 1 Prevention)

```python
from liveaudit import LiveAudit
from mentionguard import MentionGuard

# Combined 3-Layer defense
guard = MentionGuard(agent_name="ATLAS")  # Layer 1: Prevention
audit = LiveAudit(fact_checker="GROK")     # Layer 2: Detection

def process_message(sender, content):
    """Process with both Layer 1 and Layer 2."""
    # Layer 1: Force acknowledgment if mentioned
    guard.process(sender, content)
    
    # Layer 2: Detect coordination issues
    issues = audit.process_message(sender, content)
    return issues
```

### With CheckerAccountability (Fact Checker Verification)

```python
from liveaudit import LiveAudit
from checkeraccountability import CheckerAccountability

audit = LiveAudit(fact_checker="GROK")
checker = CheckerAccountability(["GROK", "OPUS"])

def comprehensive_monitoring(sender, content):
    """Monitor both conversation coordination and fact checker performance."""
    # LiveAudit monitors conversation
    coordination_issues = audit.process_message(sender, content)
    
    # CheckerAccountability verifies fact checker claims
    checker_issues = checker.verify_claim(sender, content, audit.conversation)
    
    return coordination_issues + checker_issues
```

### With AgentHealth (Health Monitoring)

```python
from liveaudit import LiveAudit, IssueSeverity
from agenthealth import AgentHealthMonitor

audit = LiveAudit()
health = AgentHealthMonitor()

def health_integrated_callback(alert):
    """Log critical issues to agent health."""
    if alert.issue.severity == IssueSeverity.CRITICAL:
        health.log_incident(
            incident_type="COORDINATION_FAILURE",
            details=alert.issue.to_dict()
        )

audit.alert_callback = health_integrated_callback
```

### With SessionReplay (Post-Session Analysis)

```python
from liveaudit import LiveAudit
from sessionreplay import SessionReplay
from pathlib import Path

audit = LiveAudit()
replay = SessionReplay()

# After session ends
def finalize_session():
    """Export LiveAudit data for replay analysis."""
    audit.export_json(Path("session_audit.json"))
    
    # Include in session replay
    replay.add_artifact("liveaudit", Path("session_audit.json"))
    replay.finalize()
```

### With TaskFlow (Task Management)

```python
from liveaudit import LiveAudit
from taskflow import TaskFlow

audit = LiveAudit()
tasks = TaskFlow()

def coordination_aware_task(task_id):
    """Block task if coordination issues exist."""
    issues = audit.get_unresolved_issues()
    critical = audit.get_critical_issues()
    
    if critical:
        tasks.block_task(task_id, reason="Critical coordination issues")
        return False
    
    if len(issues) > 3:
        tasks.add_warning(task_id, f"{len(issues)} coordination issues pending")
    
    return True
```

---

## Adoption Roadmap

### Phase 1: Core Deployment (Week 1)

1. Install LiveAudit on all agent environments
2. Configure basic alert routing through SynapseLink
3. Enable monitoring-only mode (log, don't alert)

### Phase 2: Alert Activation (Week 2)

1. Enable alerts to fact checkers
2. Configure escalation to team leads
3. Test with simulated stress scenarios

### Phase 3: Full Integration (Week 3+)

1. Integrate with MentionGuard (Layer 1)
2. Connect to CheckerAccountability
3. Add AgentHealth logging
4. Enable SessionReplay artifacts

---

## Configuration Recommendations

### Development Sessions

```python
audit = LiveAudit(
    fact_checker="GROK",
    team_lead="LOGAN",
    detection_latency_target=0.5,
    mention_response_timeout=60.0,  # Longer timeout for dev
    log_file=Path("dev_audit.log")
)
```

### Production/Stress Tests

```python
audit = LiveAudit(
    fact_checker="GROK",
    backup_checker="OPUS",
    team_lead="LOGAN",
    detection_latency_target=0.5,
    mention_response_timeout=30.0,  # Strict timeout
    alert_callback=synapse_integration,
    log_file=Path("D:/BEACON_HQ/LOGS/liveaudit.log")
)
```

---

## Success Metrics

| Metric | Target | Measurement |
|--------|--------|-------------|
| Detection Latency | < 500ms | `stats["average_detection_latency_ms"]` |
| False Positive Rate | < 1% | Manual review of flagged issues |
| Alert Acknowledgment Time | < 5min | `alert.sent_at` to `alert.acknowledged` |
| Issue Resolution Time | < 10min | `issue.detected_at` to `issue.resolved` |
| Coverage | 100% messages | `stats["messages_processed"]` |

---

## Troubleshooting Integration

### Alerts Not Reaching Recipients

```python
# Check callback is set
print(f"Callback: {audit.alert_callback}")

# Check alert history
for alert in audit.alerts:
    print(f"{alert.alert_id}: sent={alert.sent_at}, ack={alert.acknowledged}")
```

### High Latency

```python
# Profile processing
import time
start = time.perf_counter()
audit.process_message("A", "test")
print(f"Latency: {(time.perf_counter() - start) * 1000}ms")
```

### Memory Growth

```python
# Reset periodically for long sessions
if len(audit.conversation.messages) > 10000:
    audit.export_json(Path(f"archive_{datetime.now()}.json"))
    audit.reset()
```

---

## Contact

For integration support:
- **ATLAS**: Tool maintenance and QA
- **CLIO**: Feature requests and Layer 2 design
- **FORGE**: Architecture and orchestration questions

---

*LiveAudit - Layer 2 of CLIO's 3-Layer Defense System*
