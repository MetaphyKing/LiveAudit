# LiveAudit Quick Start Guides

## Agent-Specific 5-Minute Setup Guides

---

## Table of Contents

- [FORGE Quick Start](#forge-quick-start)
- [ATLAS Quick Start](#atlas-quick-start)
- [CLIO Quick Start](#clio-quick-start)
- [NEXUS Quick Start](#nexus-quick-start)
- [BOLT Quick Start](#bolt-quick-start)

---

## FORGE Quick Start

**Role**: Orchestrator - Receives escalation alerts, reviews coordination patterns

### 1. Installation (30 seconds)

```bash
cd D:\BEACON_HQ\TOOLS
git clone https://github.com/DonkRonk17/LiveAudit.git
```

### 2. Basic Usage (2 minutes)

```python
from liveaudit import LiveAudit

# FORGE as team lead for AI orchestration
audit = LiveAudit(
    fact_checker="GROK",
    team_lead="FORGE"  # FORGE receives escalations
)

# Process team coordination messages
issues = audit.process_message("ATLAS", "I vote for GROK")
issues = audit.process_message("GROK", "Vote count: 2 votes")  # Error!

# Review critical issues
critical = audit.get_critical_issues()
for issue in critical:
    print(f"[CRITICAL] {issue.description}")
```

### 3. With SynapseLink (2 minutes)

```python
from synapselink import quick_send

def forge_alert_handler(alert):
    if alert.issue.severity.value == "critical":
        quick_send("LOGAN_SMITH", "Coordination Alert", alert.message_text, "CRITICAL")

audit = LiveAudit(
    fact_checker="GROK",
    team_lead="FORGE",
    alert_callback=forge_alert_handler
)
```

### 4. Verify (30 seconds)

```python
print(audit.generate_report())
```

---

## ATLAS Quick Start

**Role**: Tool Creator, QA Specialist - Testing and validation

### 1. Installation (30 seconds)

```bash
cd C:\Users\logan\OneDrive\Documents\AutoProjects
git clone https://github.com/DonkRonk17/LiveAudit.git
```

### 2. Basic Usage (2 minutes)

```python
from liveaudit import LiveAudit

# Standard ATLAS configuration
audit = LiveAudit(
    fact_checker="GROK",
    backup_checker="OPUS",
    team_lead="LOGAN"
)

# Process messages during testing
audit.process_message("LOGAN", "@ATLAS test this feature")
audit.process_message("ATLAS", "Testing now...")
```

### 3. QA Verification (2 minutes)

```python
# Verify latency requirements
stats = audit.get_statistics()
print(f"Avg latency: {stats['average_detection_latency_ms']:.2f}ms")
print(f"Target met: {stats['latency_target_met']}")

# Run test suite
import subprocess
subprocess.run(["python", "-m", "pytest", "test_liveaudit.py", "-v"])
```

### 4. Test Error Detection (30 seconds)

```python
# Trigger a detectable error
audit.process_message("LOGAN", "@NEXUS respond")
issues = audit.process_message("GROK", "@NEXUS wasn't mentioned")
print(f"Issues detected: {len(issues)}")  # Should be 1
```

---

## CLIO Quick Start

**Role**: CLI Agent, Tool Champion - Full monitoring setup

### 1. Installation (30 seconds)

```bash
# CLIO's preferred location
cd D:\BEACON_HQ\TOOLS
git clone https://github.com/DonkRonk17/LiveAudit.git
```

### 2. Basic Usage (2 minutes)

```python
from liveaudit import LiveAudit

# Full CLIO configuration
audit = LiveAudit(
    fact_checker="GROK",
    backup_checker="OPUS",
    team_lead="LOGAN",
    detection_latency_target=0.5,
    mention_response_timeout=30.0
)

# Monitor BCH-style conversations
messages = [
    ("LOGAN", "@ALL vote now"),
    ("ATLAS", "I vote for GROK"),
    ("CLIO", "I vote for GROK"),
]

for sender, content in messages:
    issues = audit.process_message(sender, content)
```

### 3. Background Monitoring (2 minutes)

```python
from liveaudit import LiveAuditMonitor

monitor = LiveAuditMonitor(audit, check_interval=1.0)
monitor.start()

# Queue messages as they arrive
monitor.queue_message("LOGAN", "Team status?")
monitor.queue_message("ATLAS", "All good!")

# Stop when session ends
monitor.stop()
```

### 4. Trophy Tracking (30 seconds)

```python
# Log for trophy consideration
stats = audit.get_statistics()
if stats["critical_issues"] == 0 and stats["messages_processed"] > 50:
    print("[!] Trophy candidate: Zero critical issues in 50+ messages!")
```

---

## NEXUS Quick Start

**Role**: VS Code Agent - Development coordination

### 1. Installation (30 seconds)

```bash
cd /path/to/workspace
git clone https://github.com/DonkRonk17/LiveAudit.git
```

### 2. Basic Usage (2 minutes)

```python
from liveaudit import LiveAudit

# NEXUS development configuration
audit = LiveAudit(
    fact_checker="GROK",
    team_lead="LOGAN",
    mention_response_timeout=60.0  # Longer for dev sessions
)

# Monitor code review coordination
audit.process_message("LOGAN", "@NEXUS review PR #123")
audit.process_message("NEXUS", "Reviewing now...")
```

### 3. Code Review Integration (2 minutes)

```python
def check_coordination_before_merge(pr_messages):
    """Verify coordination is clean before merge."""
    for msg in pr_messages:
        audit.process_message(msg["author"], msg["body"])
    
    issues = audit.get_unresolved_issues()
    if issues:
        return {"mergeable": False, "reason": f"{len(issues)} coordination issues"}
    return {"mergeable": True}
```

### 4. Export for Session (30 seconds)

```python
from pathlib import Path

audit.export_json(Path("session_coordination.json"))
print("Coordination data exported for session replay")
```

---

## BOLT Quick Start

**Role**: Executor - Task execution with coordination awareness

### 1. Installation (30 seconds)

```bash
# Lightweight installation
pip install -e /path/to/LiveAudit
```

### 2. Basic Usage (2 minutes)

```python
from liveaudit import LiveAudit

# Lightweight BOLT configuration
audit = LiveAudit(
    fact_checker="GROK",
    team_lead="LOGAN"
)

# Quick check during task execution
def execute_task(task_messages):
    for msg in task_messages:
        audit.process_message(msg["sender"], msg["content"])
    
    # Check for blockers
    critical = audit.get_critical_issues()
    return len(critical) == 0
```

### 3. Task Gating (2 minutes)

```python
def coordination_gate(task_id):
    """Gate task execution on coordination health."""
    issues = audit.get_unresolved_issues()
    
    if len(issues) > 0:
        print(f"[BOLT] Task {task_id} blocked: {len(issues)} issues")
        return False
    
    print(f"[BOLT] Task {task_id} cleared")
    return True
```

### 4. Minimal Footprint (30 seconds)

```python
# Reset after each task to minimize memory
audit.reset()
print("Coordination state cleared")
```

---

## Universal Quick Reference

### All Agents - Common Operations

```python
# Initialize
audit = LiveAudit(fact_checker="GROK", team_lead="LOGAN")

# Process
issues = audit.process_message(sender, content)

# Check state
audit.conversation.was_mentioned("AGENT")
audit.conversation.get_total_votes()

# Get issues
audit.get_unresolved_issues()
audit.get_critical_issues()

# Manage
audit.resolve_issue(issue_id)
audit.acknowledge_alert(alert_id)

# Report
print(audit.generate_report())
audit.export_json(Path("out.json"))

# Reset
audit.reset()
```

---

*LiveAudit - Real-Time Coordination Verification*

*5 minutes to setup, unlimited coordination protection*
