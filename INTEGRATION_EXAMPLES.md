# LiveAudit Integration Examples

## Copy-Paste Ready Code for Team Brain Integration

---

## SynapseLink Integration

### Basic Alert Routing

```python
from liveaudit import LiveAudit, AlertTarget, IssueSeverity
from synapselink import quick_send

def synapse_alert_handler(alert):
    """Route LiveAudit alerts through SynapseLink."""
    recipients = []
    
    if alert.target == AlertTarget.TEAM_LEAD:
        recipients.append("LOGAN_SMITH")
    if alert.target == AlertTarget.FACT_CHECKER:
        recipients.append(f"CURSOR_{alert.recipient}")
    if alert.target == AlertTarget.BACKUP_CHECKER:
        recipients.append(f"CURSOR_{alert.recipient}")
    
    priority = "CRITICAL" if alert.issue.severity == IssueSeverity.CRITICAL else "NORMAL"
    
    quick_send(
        ",".join(recipients),
        f"[LiveAudit] {alert.issue.issue_type.value}",
        alert.message_text,
        priority=priority
    )

audit = LiveAudit(
    fact_checker="GROK",
    backup_checker="OPUS",
    team_lead="LOGAN",
    alert_callback=synapse_alert_handler
)
```

---

## MentionGuard Integration (Layer 1 + Layer 2)

### Combined Prevention and Detection

```python
from liveaudit import LiveAudit
from mentionguard import MentionGuard

class CoordinationProtector:
    """Combined Layer 1 (Prevention) + Layer 2 (Detection)."""
    
    def __init__(self, agent_name: str):
        self.guard = MentionGuard(agent_name=agent_name)  # Layer 1
        self.audit = LiveAudit(                           # Layer 2
            fact_checker="GROK",
            team_lead="LOGAN"
        )
    
    def process(self, sender: str, content: str):
        """Process message through both layers."""
        # Layer 1: Force acknowledgment if mentioned
        mention_events = self.guard.process(sender, content)
        
        # Layer 2: Detect coordination issues
        coordination_issues = self.audit.process_message(sender, content)
        
        return {
            "mention_events": mention_events,
            "coordination_issues": coordination_issues
        }
    
    def get_status(self):
        """Get combined status."""
        return {
            "pending_acks": self.guard.get_pending_count(),
            "unresolved_issues": len(self.audit.get_unresolved_issues()),
            "critical_issues": len(self.audit.get_critical_issues())
        }

# Usage
protector = CoordinationProtector(agent_name="ATLAS")
result = protector.process("LOGAN", "@ATLAS check this")
print(protector.get_status())
```

---

## CheckerAccountability Integration

### Verify Fact Checker Claims

```python
from liveaudit import LiveAudit
from checkeraccountability import CheckerAccountability

audit = LiveAudit(fact_checker="GROK", team_lead="LOGAN")
checker = CheckerAccountability(["GROK", "OPUS"])

def comprehensive_verification(sender: str, content: str):
    """Verify both coordination and fact checker accuracy."""
    # LiveAudit: Detect coordination issues
    coordination_issues = audit.process_message(sender, content)
    
    # CheckerAccountability: Verify fact checker claims
    if sender in ["GROK", "OPUS"]:
        accountability_issues = checker.verify_claim(
            sender, 
            content, 
            ground_truth={
                "mentions": dict(audit.conversation.mentions),
                "votes": audit.conversation.votes,
                "vote_count": audit.conversation.get_total_votes()
            }
        )
    else:
        accountability_issues = []
    
    return {
        "coordination": coordination_issues,
        "accountability": accountability_issues,
        "total_issues": len(coordination_issues) + len(accountability_issues)
    }

# Usage
result = comprehensive_verification("GROK", "Vote count: 5 votes total")
print(f"Total issues: {result['total_issues']}")
```

---

## AgentHealth Integration

### Log Coordination Issues to Health Monitor

```python
from liveaudit import LiveAudit, IssueSeverity
from agenthealth import AgentHealthMonitor

audit = LiveAudit()
health = AgentHealthMonitor()

def health_aware_callback(alert):
    """Log critical issues to agent health system."""
    if alert.issue.severity == IssueSeverity.CRITICAL:
        health.log_incident(
            agent=alert.issue.message.sender,
            incident_type="COORDINATION_FAILURE",
            severity="critical",
            details={
                "issue_type": alert.issue.issue_type.value,
                "description": alert.issue.description,
                "evidence": alert.issue.evidence
            }
        )
    elif alert.issue.severity == IssueSeverity.ERROR:
        health.log_warning(
            agent=alert.issue.message.sender,
            warning_type="COORDINATION_ERROR",
            message=alert.issue.description
        )

audit.alert_callback = health_aware_callback
```

---

## SessionReplay Integration

### Export Coordination Data for Replay

```python
from liveaudit import LiveAudit
from sessionreplay import SessionReplay
from pathlib import Path
from datetime import datetime

audit = LiveAudit(fact_checker="GROK", team_lead="LOGAN")
replay = SessionReplay()

def finalize_session(session_name: str):
    """Export LiveAudit data for session replay."""
    # Generate export path
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    export_path = Path(f"session_{session_name}_{timestamp}_audit.json")
    
    # Export LiveAudit data
    audit.export_json(export_path)
    
    # Add to session replay
    replay.add_artifact(
        artifact_type="liveaudit",
        filepath=export_path,
        metadata={
            "messages_processed": audit.stats["messages_processed"],
            "issues_detected": audit.stats["issues_detected"],
            "critical_issues": audit.stats["critical_issues"]
        }
    )
    
    # Include report as text
    replay.add_text_artifact(
        name="coordination_report",
        content=audit.generate_report()
    )
    
    return export_path

# Usage
export_file = finalize_session("bch_stress_test")
print(f"Coordination data exported to {export_file}")
```

---

## TaskFlow Integration

### Coordination-Aware Task Management

```python
from liveaudit import LiveAudit
from taskflow import TaskFlow, TaskStatus

audit = LiveAudit(fact_checker="GROK", team_lead="LOGAN")
tasks = TaskFlow()

def create_coordination_aware_task(task_id: str, task_messages: list):
    """Create task with coordination health check."""
    # Process task-related messages
    for msg in task_messages:
        audit.process_message(msg["sender"], msg["content"])
    
    # Check coordination health
    issues = audit.get_unresolved_issues()
    critical = audit.get_critical_issues()
    
    if critical:
        # Block task due to critical issues
        tasks.update_task(task_id, status=TaskStatus.BLOCKED)
        tasks.add_note(task_id, f"Blocked: {len(critical)} critical coordination issues")
        return False
    
    if issues:
        # Add warning but allow task
        tasks.add_warning(task_id, f"{len(issues)} coordination issues pending")
    
    tasks.update_task(task_id, status=TaskStatus.READY)
    return True

# Usage
messages = [
    {"sender": "LOGAN", "task": "deploy", "content": "@ATLAS deploy to prod"},
    {"sender": "ATLAS", "content": "Deploying now..."}
]
can_proceed = create_coordination_aware_task("deploy_001", messages)
print(f"Task can proceed: {can_proceed}")
```

---

## ConfigManager Integration

### Persistent Configuration

```python
from liveaudit import LiveAudit
from configmanager import ConfigManager
from pathlib import Path

config = ConfigManager("liveaudit")

# Load or create default config
default_config = {
    "fact_checker": "GROK",
    "backup_checker": "OPUS",
    "team_lead": "LOGAN",
    "detection_latency_target": 0.5,
    "mention_response_timeout": 30.0,
    "log_file": "D:/BEACON_HQ/LOGS/liveaudit.log"
}

saved_config = config.load() or default_config

# Create LiveAudit with config
audit = LiveAudit(
    fact_checker=saved_config["fact_checker"],
    backup_checker=saved_config["backup_checker"],
    team_lead=saved_config["team_lead"],
    detection_latency_target=saved_config["detection_latency_target"],
    mention_response_timeout=saved_config["mention_response_timeout"],
    log_file=Path(saved_config["log_file"]) if saved_config.get("log_file") else None
)

# Save config for next session
config.save(saved_config)
```

---

## MemoryBridge Integration

### Persist Coordination State

```python
from liveaudit import LiveAudit
from memorybridge import MemoryBridge
from pathlib import Path
import json

audit = LiveAudit(fact_checker="GROK", team_lead="LOGAN")
memory = MemoryBridge()

def save_coordination_state(session_id: str):
    """Save coordination state to memory."""
    state = {
        "messages": len(audit.conversation.messages),
        "participants": list(audit.conversation.participants),
        "mentions": dict(audit.conversation.mentions),
        "votes": audit.conversation.votes,
        "issues": [i.to_dict() for i in audit.issues],
        "stats": audit.get_statistics()
    }
    
    memory.store(
        key=f"liveaudit_session_{session_id}",
        value=json.dumps(state),
        tags=["liveaudit", "coordination", session_id]
    )
    
    return state

def load_coordination_state(session_id: str):
    """Load coordination state from memory."""
    stored = memory.retrieve(f"liveaudit_session_{session_id}")
    if stored:
        return json.loads(stored)
    return None

# Usage
save_coordination_state("session_001")
previous = load_coordination_state("session_001")
print(f"Previous session had {previous['messages']} messages")
```

---

## CollabSession Integration

### Multi-Agent Session Coordination

```python
from liveaudit import LiveAudit, LiveAuditMonitor
from collabsession import CollabSession

audit = LiveAudit(fact_checker="GROK", team_lead="LOGAN")
monitor = LiveAuditMonitor(audit, check_interval=1.0)

class CoordinatedCollabSession:
    """Collaboration session with real-time coordination monitoring."""
    
    def __init__(self, session_name: str, participants: list):
        self.session = CollabSession(session_name, participants)
        self.audit = LiveAudit(
            fact_checker=participants[0] if participants else "GROK",
            team_lead="LOGAN"
        )
        self.monitor = LiveAuditMonitor(self.audit)
    
    def start(self):
        """Start session with monitoring."""
        self.session.start()
        self.monitor.start()
    
    def send_message(self, sender: str, content: str):
        """Send message with coordination tracking."""
        self.session.send(sender, content)
        self.monitor.queue_message(sender, content)
    
    def get_coordination_status(self):
        """Get current coordination health."""
        return {
            "messages": self.audit.stats["messages_processed"],
            "issues": len(self.audit.get_unresolved_issues()),
            "critical": len(self.audit.get_critical_issues()),
            "healthy": len(self.audit.get_critical_issues()) == 0
        }
    
    def end(self):
        """End session and export coordination data."""
        self.monitor.stop()
        self.session.end()
        return self.audit.generate_report()

# Usage
collab = CoordinatedCollabSession("sprint_planning", ["ATLAS", "GROK", "CLIO"])
collab.start()
collab.send_message("LOGAN", "@ALL sprint planning begins")
collab.send_message("ATLAS", "Ready!")
print(collab.get_coordination_status())
report = collab.end()
```

---

## TokenTracker Integration

### Monitor Token Usage During Coordination

```python
from liveaudit import LiveAudit
from tokentracker import TokenTracker

audit = LiveAudit(fact_checker="GROK", team_lead="LOGAN")
tracker = TokenTracker()

def tracked_process_message(sender: str, content: str):
    """Process message with token tracking."""
    # Track input tokens
    input_tokens = tracker.count_tokens(content)
    tracker.log_usage("liveaudit_input", input_tokens)
    
    # Process message
    issues = audit.process_message(sender, content)
    
    # Track output tokens (alerts)
    for issue in issues:
        output_tokens = tracker.count_tokens(issue.description)
        tracker.log_usage("liveaudit_alert", output_tokens)
    
    return issues

# Usage
issues = tracked_process_message("LOGAN", "@ATLAS check this long message content")
print(f"Total tokens used: {tracker.get_session_total()}")
```

---

## Complete Integration Example

### Full Team Brain Coordination Stack

```python
from liveaudit import LiveAudit, LiveAuditMonitor, AlertTarget, IssueSeverity
from synapselink import quick_send
from mentionguard import MentionGuard
from agenthealth import AgentHealthMonitor
from pathlib import Path

class TeamBrainCoordinator:
    """Complete coordination stack for Team Brain operations."""
    
    def __init__(self, agent_name: str):
        self.agent_name = agent_name
        
        # Layer 1: Prevention
        self.guard = MentionGuard(agent_name=agent_name)
        
        # Layer 2: Detection
        self.audit = LiveAudit(
            fact_checker="GROK",
            backup_checker="OPUS",
            team_lead="LOGAN",
            alert_callback=self._alert_handler
        )
        
        # Health monitoring
        self.health = AgentHealthMonitor()
        
        # Background monitor
        self.monitor = LiveAuditMonitor(self.audit)
    
    def _alert_handler(self, alert):
        """Route alerts through Synapse and log to health."""
        # Route through Synapse
        recipients = self._get_recipients(alert)
        priority = "CRITICAL" if alert.issue.severity == IssueSeverity.CRITICAL else "NORMAL"
        
        quick_send(
            recipients,
            f"[{self.agent_name}] Coordination Alert",
            alert.message_text,
            priority=priority
        )
        
        # Log to health
        if alert.issue.severity == IssueSeverity.CRITICAL:
            self.health.log_incident(
                agent=alert.issue.message.sender,
                incident_type="COORDINATION_FAILURE",
                details=alert.issue.to_dict()
            )
    
    def _get_recipients(self, alert):
        """Map alert targets to Synapse recipients."""
        recipients = []
        if alert.target == AlertTarget.TEAM_LEAD:
            recipients.append("LOGAN_SMITH")
        if alert.target in [AlertTarget.FACT_CHECKER, AlertTarget.BACKUP_CHECKER]:
            recipients.append(f"CURSOR_{alert.recipient}")
        return ",".join(recipients)
    
    def start(self):
        """Start coordination monitoring."""
        self.monitor.start()
    
    def process(self, sender: str, content: str):
        """Process message through full stack."""
        # Layer 1
        self.guard.process(sender, content)
        
        # Layer 2
        issues = self.audit.process_message(sender, content)
        
        return issues
    
    def get_status(self):
        """Get full coordination status."""
        return {
            "agent": self.agent_name,
            "pending_acks": self.guard.get_pending_count(),
            "messages": self.audit.stats["messages_processed"],
            "issues": len(self.audit.get_unresolved_issues()),
            "critical": len(self.audit.get_critical_issues()),
            "latency_ms": self.audit.stats["average_detection_latency_ms"]
        }
    
    def stop(self):
        """Stop monitoring and export data."""
        self.monitor.stop()
        self.audit.export_json(Path(f"{self.agent_name}_coordination.json"))
        return self.audit.generate_report()

# Usage
coordinator = TeamBrainCoordinator(agent_name="ATLAS")
coordinator.start()

coordinator.process("LOGAN", "@ATLAS status report")
coordinator.process("ATLAS", "All systems operational")
coordinator.process("GROK", "I vote for ATLAS")

print(coordinator.get_status())
report = coordinator.stop()
```

---

*LiveAudit Integration Examples*

*Copy, paste, and customize for your Team Brain workflow*
