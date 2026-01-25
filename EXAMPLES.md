# LiveAudit Examples

## 10+ Real-World Examples with Expected Output

---

## Table of Contents

1. [Basic Initialization](#example-1-basic-initialization)
2. [Processing Messages](#example-2-processing-messages)
3. [Mention Tracking](#example-3-mention-tracking)
4. [Vote Monitoring](#example-4-vote-monitoring)
5. [Detecting False Mention Claims](#example-5-detecting-false-mention-claims)
6. [Detecting Vote Count Errors](#example-6-detecting-vote-count-errors)
7. [Self-Exclusion Detection](#example-7-self-exclusion-detection)
8. [Custom Alert Callbacks](#example-8-custom-alert-callbacks)
9. [Background Monitoring](#example-9-background-monitoring)
10. [Full BCH Stress Test Simulation](#example-10-full-bch-stress-test-simulation)
11. [JSON Export and Reporting](#example-11-json-export-and-reporting)
12. [Integration with SynapseLink](#example-12-integration-with-synapselink)

---

## Example 1: Basic Initialization

```python
from liveaudit import LiveAudit

# Initialize with default settings
audit = LiveAudit()

# Initialize with custom settings
audit = LiveAudit(
    fact_checker="GROK",
    backup_checker="OPUS",
    team_lead="LOGAN",
    detection_latency_target=0.5,  # 500ms
    mention_response_timeout=30.0   # 30 seconds
)

print(f"Fact Checker: {audit.fact_checker}")
print(f"Team Lead: {audit.team_lead}")
print(f"Latency Target: {audit.detection_latency_target * 1000}ms")
```

**Expected Output:**

```
Fact Checker: GROK
Team Lead: LOGAN
Latency Target: 500.0ms
```

---

## Example 2: Processing Messages

```python
from liveaudit import LiveAudit

audit = LiveAudit()

# Process messages and track statistics
audit.process_message("LOGAN", "Good morning team!")
audit.process_message("ATLAS", "Good morning!")
audit.process_message("GROK", "Ready for the day")
audit.process_message("CLIO", "Let's get started")

# Check statistics
stats = audit.get_statistics()
print(f"Messages processed: {stats['messages_processed']}")
print(f"Participants: {list(audit.conversation.participants)}")
print(f"Issues detected: {stats['issues_detected']}")
print(f"Avg latency: {stats['average_detection_latency_ms']:.2f}ms")
```

**Expected Output:**

```
Messages processed: 4
Participants: ['LOGAN', 'ATLAS', 'GROK', 'CLIO']
Issues detected: 0
Avg latency: 0.35ms
```

---

## Example 3: Mention Tracking

```python
from liveaudit import LiveAudit

audit = LiveAudit()

# Process messages with @mentions
audit.process_message("LOGAN", "@ATLAS can you check this?")
audit.process_message("LOGAN", "@GROK @OPUS please review")
audit.process_message("ATLAS", "I'll check it now")

# Query mention state
print(f"ATLAS mentioned: {audit.conversation.was_mentioned('atlas')}")
print(f"ATLAS mention count: {audit.conversation.get_mention_count('atlas')}")
print(f"GROK mentioned: {audit.conversation.was_mentioned('grok')}")
print(f"NEXUS mentioned: {audit.conversation.was_mentioned('nexus')}")

# Check pending mentions (agents who haven't responded)
print(f"Pending: {list(audit.conversation.pending_mentions.keys())}")
```

**Expected Output:**

```
ATLAS mentioned: True
ATLAS mention count: 1
GROK mentioned: True
NEXUS mentioned: False
Pending: ['grok', 'opus']
```

---

## Example 4: Vote Monitoring

```python
from liveaudit import LiveAudit

audit = LiveAudit()

# Process vote messages
audit.process_message("LOGAN", "Vote for fact checker. Options: GROK or OPUS")
audit.process_message("ATLAS", "I vote for GROK")
audit.process_message("CLIO", "My vote: GROK")
audit.process_message("NEXUS", "+1 for OPUS")
audit.process_message("GEMINI", "voting for GROK")

# Query vote state
print(f"Total votes: {audit.conversation.get_total_votes()}")
print(f"Votes for GROK: {audit.conversation.get_vote_count('grok')}")
print(f"Votes for OPUS: {audit.conversation.get_vote_count('opus')}")
print(f"Voters: {audit.conversation.get_voters()}")
print(f"ATLAS voted: {audit.conversation.agent_voted('ATLAS')}")
print(f"LOGAN voted: {audit.conversation.agent_voted('LOGAN')}")
```

**Expected Output:**

```
Total votes: 4
Votes for GROK: 3
Votes for OPUS: 1
Voters: ['ATLAS', 'CLIO', 'NEXUS', 'GEMINI']
ATLAS voted: True
LOGAN voted: False
```

---

## Example 5: Detecting False Mention Claims

```python
from liveaudit import LiveAudit

def alert_handler(alert):
    print(f"[ALERT] To {alert.recipient}: {alert.message_text}")

audit = LiveAudit(
    fact_checker="GROK",
    team_lead="LOGAN",
    alert_callback=alert_handler
)

# Setup: ATLAS is @mentioned
print("Setting up scenario...")
audit.process_message("LOGAN", "@ATLAS please verify the data")
audit.process_message("ATLAS", "Verifying now...")

# GROK makes FALSE claim that ATLAS wasn't mentioned
print("\nGROK makes false claim:")
issues = audit.process_message(
    "GROK", 
    "Verification complete. @ATLAS wasn't mentioned in this conversation."
)

print(f"\nIssues detected: {len(issues)}")
for issue in issues:
    print(f"  Type: {issue.issue_type.value}")
    print(f"  Severity: {issue.severity.value}")
    print(f"  Description: {issue.description}")
```

**Expected Output:**

```
Setting up scenario...

GROK makes false claim:
[ALERT] To LOGAN: [CRITICAL] LiveAudit detected: GROK claimed @atlas was NOT mentioned, but @atlas WAS mentioned 1 times
[ALERT] To GROK: [CRITICAL] LiveAudit detected: GROK claimed @atlas was NOT mentioned, but @atlas WAS mentioned 1 times

Issues detected: 1
  Type: mention_claim_false
  Severity: critical
  Description: GROK claimed @atlas was NOT mentioned, but @atlas WAS mentioned 1 times
```

---

## Example 6: Detecting Vote Count Errors

```python
from liveaudit import LiveAudit

def alert_handler(alert):
    print(f"[{alert.issue.severity.value.upper()}] {alert.message_text}")

audit = LiveAudit(fact_checker="GROK", alert_callback=alert_handler)

# 4 agents vote
audit.process_message("ATLAS", "I vote for GROK")
audit.process_message("CLIO", "I vote for GROK")
audit.process_message("NEXUS", "I vote for GROK")
audit.process_message("OPUS", "I vote for GROK")

print(f"Actual votes: {audit.conversation.get_total_votes()}")

# GROK reports wrong count
print("\nGROK reports incorrect count:")
issues = audit.process_message("GROK", "Vote tally: 7 votes for GROK")

for issue in issues:
    print(f"\nIssue: {issue.issue_type.value}")
    print(f"Evidence: claimed {issue.evidence['claimed_count']}, actual {issue.evidence['actual_count']}")
```

**Expected Output:**

```
Actual votes: 4

GROK reports incorrect count:
[CRITICAL] [CRITICAL] LiveAudit detected: GROK claimed 7 votes, but actual count is 4 (off by 3)

Issue: vote_count_error
Evidence: claimed 7, actual 4
```

---

## Example 7: Self-Exclusion Detection

```python
from liveaudit import LiveAudit

def alert_handler(alert):
    print(f"[ALERT] {alert.message_text}")

audit = LiveAudit(fact_checker="GROK", alert_callback=alert_handler)

# GROK votes + 2 others vote
audit.process_message("GROK", "I vote for X")
audit.process_message("ATLAS", "I vote for X")
audit.process_message("CLIO", "I vote for X")

print(f"Total votes: {audit.conversation.get_total_votes()}")
print(f"GROK voted: {audit.conversation.agent_voted('GROK')}")

# GROK counts votes but forgets to count their own
print("\nGROK counts votes (forgetting self):")
issues = audit.process_message("GROK", "Vote count: 2 votes for X")

for issue in issues:
    print(f"\nIssue Type: {issue.issue_type.value}")
    print(f"Description: {issue.description}")
```

**Expected Output:**

```
Total votes: 3
GROK voted: True

GROK counts votes (forgetting self):
[ALERT] [ERROR] LiveAudit detected: GROK appears to have forgotten to count their own vote (claimed 2, but they voted too, making it 3)

Issue Type: vote_self_exclusion
Description: GROK appears to have forgotten to count their own vote (claimed 2, but they voted too, making it 3)
```

---

## Example 8: Custom Alert Callbacks

```python
from liveaudit import LiveAudit, IssueSeverity

# Track alerts for analysis
alerts_log = []

def logging_alert_handler(alert):
    """Log all alerts with timestamp."""
    log_entry = {
        "time": alert.created_at.isoformat(),
        "severity": alert.issue.severity.value,
        "recipient": alert.recipient,
        "issue_type": alert.issue.issue_type.value,
        "message": alert.message_text
    }
    alerts_log.append(log_entry)
    
    # Print colored output based on severity
    if alert.issue.severity == IssueSeverity.CRITICAL:
        print(f"!!! CRITICAL !!! -> {alert.recipient}: {alert.message_text}")
    elif alert.issue.severity == IssueSeverity.ERROR:
        print(f"[ERROR] -> {alert.recipient}: {alert.message_text}")
    else:
        print(f"[WARNING] -> {alert.recipient}: {alert.message_text}")

audit = LiveAudit(
    fact_checker="GROK",
    team_lead="LOGAN",
    alert_callback=logging_alert_handler
)

# Trigger some alerts
audit.process_message("LOGAN", "@ATLAS check this")
audit.process_message("GROK", "@ATLAS wasn't mentioned")

print(f"\nTotal alerts logged: {len(alerts_log)}")
for log in alerts_log:
    print(f"  {log['severity']}: {log['issue_type']} -> {log['recipient']}")
```

**Expected Output:**

```
!!! CRITICAL !!! -> LOGAN: [CRITICAL] LiveAudit detected: GROK claimed @atlas was NOT mentioned, but @atlas WAS mentioned 1 times
!!! CRITICAL !!! -> GROK: [CRITICAL] LiveAudit detected: GROK claimed @atlas was NOT mentioned, but @atlas WAS mentioned 1 times

Total alerts logged: 2
  critical: mention_claim_false -> LOGAN
  critical: mention_claim_false -> GROK
```

---

## Example 9: Background Monitoring

```python
import time
from liveaudit import LiveAudit, LiveAuditMonitor

def alert_handler(alert):
    print(f"[BACKGROUND ALERT] {alert.message_text}")

audit = LiveAudit(
    fact_checker="GROK",
    team_lead="LOGAN",
    alert_callback=alert_handler
)

# Create background monitor
monitor = LiveAuditMonitor(audit, check_interval=0.5)

# Start monitoring
print("Starting background monitor...")
monitor.start()
print(f"Monitor running: {monitor.is_running}")

# Queue messages (simulating real-time stream)
print("\nQueuing messages...")
monitor.queue_message("LOGAN", "@ATLAS status report")
monitor.queue_message("ATLAS", "All systems nominal")
monitor.queue_message("GROK", "I vote for ATLAS")

# Wait for processing
time.sleep(0.5)

# Check stats
print(f"\nMessages processed: {audit.stats['messages_processed']}")
print(f"Participants: {list(audit.conversation.participants)}")

# Stop monitoring
monitor.stop()
print(f"\nMonitor running: {monitor.is_running}")
```

**Expected Output:**

```
Starting background monitor...
Monitor running: True

Queuing messages...

Messages processed: 3
Participants: ['LOGAN', 'ATLAS', 'GROK']

Monitor running: False
```

---

## Example 10: Full BCH Stress Test Simulation

```python
from liveaudit import LiveAudit

def alert_handler(alert):
    print(f"\n>>> ALERT to {alert.recipient} ({alert.target.value}):")
    print(f"    {alert.message_text}\n")

audit = LiveAudit(
    fact_checker="GROK",
    backup_checker="OPUS",
    team_lead="LOGAN",
    alert_callback=alert_handler
)

print("=" * 60)
print("BCH MOBILE STRESS TEST SIMULATION")
print("=" * 60)

# Simulate the actual BCH stress test conversation
messages = [
    ("LOGAN", "Let's vote on the fact checker. @ALL please vote."),
    ("GROK", "I vote for GROK as fact checker"),
    ("OPUS", "I vote for GROK"),
    ("GEMINI", "@ATLAS are you there? I vote for GROK"),
    ("ATLAS", "I vote for GROK"),
    ("NEXUS", "I vote for GROK"),
    ("CLIO", "I vote for GROK as well"),
    # GROK makes multiple errors in their summary
    ("GROK", "Vote count complete: 5 votes for GROK. @GEMINI wasn't mentioned."),
]

for sender, content in messages:
    print(f"\n[{sender}]: {content}")
    issues = audit.process_message(sender, content)
    
    for issue in issues:
        print(f"  !! [{issue.severity.value.upper()}] {issue.description}")

# Generate final report
print("\n" + audit.generate_report())
```

**Expected Output:**

```
============================================================
BCH MOBILE STRESS TEST SIMULATION
============================================================

[LOGAN]: Let's vote on the fact checker. @ALL please vote.

[GROK]: I vote for GROK as fact checker

[OPUS]: I vote for GROK

[GEMINI]: @ATLAS are you there? I vote for GROK

[ATLAS]: I vote for GROK

[NEXUS]: I vote for GROK

[CLIO]: I vote for GROK as well

[GROK]: Vote count complete: 5 votes for GROK. @GEMINI wasn't mentioned.

>>> ALERT to LOGAN (team_lead):
    [CRITICAL] LiveAudit detected: GROK claimed 5 votes, but actual count is 6 (off by 1)

>>> ALERT to GROK (fact_checker):
    [CRITICAL] LiveAudit detected: GROK claimed 5 votes, but actual count is 6 (off by 1)

  !! [ERROR] GROK claimed 5 votes, but actual count is 6 (off by 1)
  !! [ERROR] GROK appears to have forgotten to count their own vote (claimed 5, but they voted too, making it 6)

============================================================
LIVEAUDIT REAL-TIME VERIFICATION REPORT
============================================================
Generated: 2026-01-24 15:30:00

CONFIGURATION
----------------------------------------
Fact Checker: GROK
Backup Checker: OPUS
Team Lead: LOGAN
Detection Latency Target: 500ms

STATISTICS
----------------------------------------
Messages Processed: 8
Issues Detected: 2
Critical Issues: 0
Alerts Sent: 2
Avg Detection Latency: 0.42ms
Latency Target Met: Yes
...
```

---

## Example 11: JSON Export and Reporting

```python
from liveaudit import LiveAudit
from pathlib import Path
import json

audit = LiveAudit(fact_checker="GROK", team_lead="LOGAN")

# Process some messages
audit.process_message("LOGAN", "@ATLAS check status")
audit.process_message("ATLAS", "Status: OK")
audit.process_message("GROK", "I vote for ATLAS")

# Generate text report
print("TEXT REPORT:")
print(audit.generate_report())

# Export to JSON
export_path = Path("audit_export.json")
audit.export_json(export_path)

# Read and display JSON
with open(export_path) as f:
    data = json.load(f)

print("\nJSON EXPORT SUMMARY:")
print(f"  Messages: {data['conversation_state']['message_count']}")
print(f"  Participants: {data['conversation_state']['participants']}")
print(f"  Issues: {data['statistics']['total_issues']}")
print(f"  Latency met: {data['statistics']['latency_target_met']}")

# Cleanup
export_path.unlink()
```

**Expected Output:**

```
TEXT REPORT:
============================================================
LIVEAUDIT REAL-TIME VERIFICATION REPORT
============================================================
Generated: 2026-01-24 15:35:00

CONFIGURATION
----------------------------------------
Fact Checker: GROK
Backup Checker: OPUS
Team Lead: LOGAN
Detection Latency Target: 500ms

STATISTICS
----------------------------------------
Messages Processed: 3
Issues Detected: 0
Critical Issues: 0
Alerts Sent: 0
Avg Detection Latency: 0.28ms
Latency Target Met: Yes
...

JSON EXPORT SUMMARY:
  Messages: 3
  Participants: ['LOGAN', 'ATLAS', 'GROK']
  Issues: 0
  Latency met: True
```

---

## Example 12: Integration with SynapseLink

```python
from liveaudit import LiveAudit, AlertTarget, IssueSeverity

# Simulated SynapseLink integration
def synapse_send(recipients, subject, body, priority="NORMAL"):
    """Simulated SynapseLink quick_send."""
    print(f"[SYNAPSE] To: {recipients}")
    print(f"[SYNAPSE] Subject: {subject}")
    print(f"[SYNAPSE] Priority: {priority}")
    print(f"[SYNAPSE] Body: {body[:100]}...")

def synapse_alert_handler(alert):
    """Route LiveAudit alerts through SynapseLink."""
    # Map alert targets to Synapse recipients
    recipients = []
    
    if alert.target == AlertTarget.TEAM_LEAD:
        recipients.append("LOGAN_SMITH")
    if alert.target == AlertTarget.FACT_CHECKER:
        recipients.append(f"CURSOR_{alert.recipient}")
    if alert.target == AlertTarget.BACKUP_CHECKER:
        recipients.append(f"CURSOR_{alert.recipient}")
    
    # Determine priority
    if alert.issue.severity == IssueSeverity.CRITICAL:
        priority = "CRITICAL"
    elif alert.issue.severity == IssueSeverity.ERROR:
        priority = "HIGH"
    else:
        priority = "NORMAL"
    
    # Send through Synapse
    synapse_send(
        recipients=",".join(recipients),
        subject=f"[LiveAudit] {alert.issue.issue_type.value}",
        body=alert.message_text,
        priority=priority
    )

# Create audit with Synapse integration
audit = LiveAudit(
    fact_checker="GROK",
    backup_checker="OPUS",
    team_lead="LOGAN",
    alert_callback=synapse_alert_handler
)

# Trigger an alert
print("Triggering coordination error...\n")
audit.process_message("LOGAN", "@ATLAS respond")
audit.process_message("GROK", "@ATLAS wasn't mentioned at all")
```

**Expected Output:**

```
Triggering coordination error...

[SYNAPSE] To: LOGAN_SMITH
[SYNAPSE] Subject: [LiveAudit] mention_claim_false
[SYNAPSE] Priority: CRITICAL
[SYNAPSE] Body: [CRITICAL] LiveAudit detected: GROK claimed @atlas was NOT mentioned, but @atlas WAS...

[SYNAPSE] To: CURSOR_GROK
[SYNAPSE] Subject: [LiveAudit] mention_claim_false
[SYNAPSE] Priority: CRITICAL
[SYNAPSE] Body: [CRITICAL] LiveAudit detected: GROK claimed @atlas was NOT mentioned, but @atlas WAS...
```

---

## Summary

These examples demonstrate:

1. **Basic Operations**: Initialization, message processing, statistics
2. **State Tracking**: Mentions, votes, participants
3. **Error Detection**: False claims, vote errors, self-exclusion
4. **Alert System**: Custom callbacks, severity routing
5. **Background Monitoring**: Daemon mode for continuous operation
6. **Reporting**: Text reports and JSON export
7. **Integration**: SynapseLink and other Team Brain tools

For more examples, see the test suite in `test_liveaudit.py`.
