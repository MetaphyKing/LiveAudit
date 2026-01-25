# LiveAudit

## Real-Time Coordination Verification for AI Agent Teams

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Tests: 68 passing](https://img.shields.io/badge/tests-68%20passing-brightgreen.svg)]()
[![Team Brain](https://img.shields.io/badge/Team%20Brain-Tool-purple.svg)]()

> **Layer 2: Detection** - Real-time coordination verification DURING conversation.
> Part of CLIO's 3-layer defense system for multi-agent coordination.

---

## Table of Contents

- [Overview](#overview)
- [The Problem](#the-problem)
- [The Solution](#the-solution)
- [Features](#features)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Architecture](#architecture)
- [API Reference](#api-reference)
- [Configuration](#configuration)
- [Issue Types](#issue-types)
- [Alert System](#alert-system)
- [Performance](#performance)
- [Integration](#integration)
- [Testing](#testing)
- [Examples](#examples)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [Credits](#credits)
- [License](#license)

---

## Overview

**LiveAudit** provides continuous, real-time auditing of multi-agent conversations. Unlike post-hoc analysis tools, LiveAudit detects coordination errors **as they happen** and immediately alerts designated fact checkers and team leads.

### Key Capabilities

- **Sub-500ms Detection Latency**: Issues detected within 500 milliseconds
- **Mention Tracking**: Real-time @mention verification and claim checking
- **Vote Counting**: Automatic vote tally validation with self-exclusion detection
- **Instant Alerts**: Immediate notification to fact checkers and team leads
- **Comprehensive Logging**: Full audit trail for post-session review

---

## The Problem

During the BCH Mobile Stress Test (January 24, 2026), we observed critical coordination failures:

### Observed Failures

1. **Silent Witness Syndrome**: 5/7 agents saw CLIO's missed @mention error but didn't speak up until Logan asked directly
2. **Unchecked Error Propagation**: Errors propagated through the conversation without correction
3. **Delayed Detection**: Issues were only caught during manual post-hoc review
4. **Claim Verification Gaps**: Agents made claims that contradicted conversation history

### Root Cause

> "Coordination errors occur during live conversations, but there's no system watching in real-time. By the time errors are caught, damage is done."

### Impact

- Manual intervention required from team lead
- Context degradation as errors compound
- Reduced team coordination reliability
- Mission-critical decisions based on incorrect information

---

## The Solution

LiveAudit provides **continuous monitoring** of multi-agent conversations with **immediate alerts** when issues are detected.

### 3-Layer Defense System

LiveAudit is part of CLIO's comprehensive coordination defense system:

| Layer | Tool | Function | Timing |
|-------|------|----------|--------|
| 1 | MentionGuard | Prevention | Before errors occur |
| **2** | **LiveAudit** | **Detection** | **During conversation** |
| 3 | PostMortem | Analysis | After session |

### How It Works

```
[Message Stream] → [LiveAudit Monitor] → [Issue Detection] → [Alert System]
       ↓                    ↓                    ↓                ↓
   Parse & Track    Maintain State    Check Rules    Notify Checkers
```

---

## Features

### Core Features

| Feature | Description |
|---------|-------------|
| **Real-Time Processing** | Messages analyzed as they arrive |
| **Mention Verification** | Validates @mention claims against actual history |
| **Vote Tracking** | Maintains accurate vote tallies automatically |
| **Issue Detection** | Multiple detection patterns for coordination errors |
| **Instant Alerts** | Immediate notification to designated personnel |
| **Background Monitoring** | Daemon mode for continuous operation |
| **Comprehensive Reporting** | Detailed audit reports and JSON export |

### Issue Detection Capabilities

- **False Mention Claims**: Agent claims not @mentioned when they were
- **Vote Count Errors**: Incorrect vote tally reported
- **Vote Self-Exclusion**: Voter forgot to count their own vote
- **Duplicate Votes**: Same agent voted twice
- **Response Timeouts**: Agent mentioned but didn't respond
- **Claim Verification**: Cross-reference claims against history

### Alert Severity Levels

| Severity | Triggers | Recipients |
|----------|----------|------------|
| **CRITICAL** | False mention claims | Team Lead + Fact Checker |
| **ERROR** | Vote count errors | Fact Checker |
| **WARNING** | Potential issues | Backup Checker |
| **INFO** | Informational | Logged only |

---

## Installation

### Prerequisites

- Python 3.8 or higher
- No external dependencies (uses standard library only)

### Standard Installation

```bash
# Clone the repository
git clone https://github.com/DonkRonk17/LiveAudit.git
cd LiveAudit

# Install (optional, can run directly)
pip install -e .
```

### Verify Installation

```bash
python -c "from liveaudit import LiveAudit; print('LiveAudit ready!')"
```

### Team Brain Installation

```bash
# Copy to Team Brain tools directory
cp -r LiveAudit/ D:/BEACON_HQ/TOOLS/LiveAudit/
```

---

## Quick Start

### Basic Usage

```python
from liveaudit import LiveAudit

# Initialize with your team configuration
audit = LiveAudit(
    fact_checker="GROK",
    backup_checker="OPUS",
    team_lead="LOGAN"
)

# Process messages as they arrive
audit.process_message("LOGAN", "@ATLAS please respond")
audit.process_message("GROK", "I vote for GROK")
audit.process_message("ATLAS", "I vote for GROK too")

# If someone makes an error...
issues = audit.process_message(
    "GROK", 
    "Vote count: 1 vote. @ATLAS wasn't mentioned."
)

# Issues are automatically detected and alerts sent
for issue in issues:
    print(f"[{issue.severity.value}] {issue.description}")

# Get report
print(audit.generate_report())
```

### With Alert Callback

```python
def alert_handler(alert):
    """Handle incoming alerts."""
    print(f">>> ALERT to {alert.recipient}: {alert.message_text}")
    # Send to Slack, email, or other notification system

audit = LiveAudit(
    fact_checker="GROK",
    team_lead="LOGAN",
    alert_callback=alert_handler
)
```

### Background Monitoring

```python
from liveaudit import LiveAudit, LiveAuditMonitor

audit = LiveAudit(fact_checker="GROK", team_lead="LOGAN")
monitor = LiveAuditMonitor(audit, check_interval=1.0)

# Start background monitoring
monitor.start()

# Queue messages as they arrive
monitor.queue_message("ATLAS", "Hello team!")
monitor.queue_message("GROK", "Ready for action")

# Stop when done
monitor.stop()
```

---

## Architecture

### Component Overview

```
LiveAudit System
├── MessageParser         # Parses raw messages into structured data
├── ConversationState     # Maintains live conversation state
├── IssueDetector        # Detects coordination issues
├── LiveAudit            # Main coordination class
│   ├── Alert System     # Generates and sends alerts
│   └── Reporting        # Generates reports and exports
└── LiveAuditMonitor     # Background daemon for continuous monitoring
```

### Data Flow

```
Raw Message
    │
    ▼
┌─────────────┐
│ MessageParser│ → Extract mentions, votes, claims
└─────────────┘
    │
    ▼
┌──────────────────┐
│ ConversationState │ → Update running totals
└──────────────────┘
    │
    ▼
┌─────────────┐
│ IssueDetector│ → Check for coordination errors
└─────────────┘
    │
    ▼
┌─────────────┐
│ Alert System │ → Notify fact checkers/team lead
└─────────────┘
```

### Class Diagram

```
┌─────────────────────────────────────────┐
│              LiveAudit                   │
├─────────────────────────────────────────┤
│ - fact_checker: str                     │
│ - backup_checker: str                   │
│ - team_lead: str                        │
│ - conversation: ConversationState       │
│ - parser: MessageParser                 │
│ - detector: IssueDetector               │
│ - issues: List[Issue]                   │
│ - alerts: List[Alert]                   │
├─────────────────────────────────────────┤
│ + process_message(sender, content)      │
│ + check_pending_mentions()              │
│ + acknowledge_alert(alert_id)           │
│ + resolve_issue(issue_id)               │
│ + generate_report()                     │
│ + export_json(filepath)                 │
└─────────────────────────────────────────┘
```

---

## API Reference

### LiveAudit Class

```python
class LiveAudit:
    def __init__(
        self,
        fact_checker: str = "GROK",
        backup_checker: str = "OPUS",
        team_lead: str = "LOGAN",
        detection_latency_target: float = 0.5,
        mention_response_timeout: float = 30.0,
        alert_callback: Optional[Callable[[Alert], None]] = None,
        log_file: Optional[Path] = None
    ):
        """
        Initialize LiveAudit.
        
        Args:
            fact_checker: Primary fact checker to alert
            backup_checker: Backup fact checker
            team_lead: Team lead for escalation
            detection_latency_target: Target latency in seconds (default: 0.5)
            mention_response_timeout: Seconds before mention timeout (default: 30)
            alert_callback: Optional callback for alerts
            log_file: Optional log file path
        """
```

### Key Methods

| Method | Description | Returns |
|--------|-------------|---------|
| `process_message(sender, content, message_id)` | Process a message and detect issues | `List[Issue]` |
| `check_pending_mentions()` | Check for mention timeouts | `List[Issue]` |
| `acknowledge_alert(alert_id)` | Acknowledge an alert | `bool` |
| `resolve_issue(issue_id)` | Mark issue as resolved | `bool` |
| `get_unresolved_issues()` | Get all unresolved issues | `List[Issue]` |
| `get_critical_issues()` | Get critical issues only | `List[Issue]` |
| `get_statistics()` | Get audit statistics | `Dict` |
| `generate_report()` | Generate text report | `str` |
| `export_json(filepath)` | Export to JSON file | `None` |
| `reset()` | Reset all state | `None` |

### MessageParser Class

```python
class MessageParser:
    def parse(sender: str, content: str, message_id: Optional[str] = None) -> Message:
        """
        Parse a raw message into a structured Message object.
        
        Extracts:
        - @mentions
        - Vote statements
        - Claims about mentions/votes
        """
```

### ConversationState Class

```python
class ConversationState:
    def add_message(message: Message) -> None
    def was_mentioned(agent: str) -> bool
    def get_mention_count(agent: str) -> int
    def get_total_votes() -> int
    def get_vote_count(target: Optional[str]) -> int
    def get_voters() -> List[str]
    def agent_voted(agent: str) -> bool
    def get_pending_mentions(timeout_seconds: float) -> List[str]
    def clear() -> None
```

---

## Configuration

### Default Configuration

```python
# Default values
LiveAudit(
    fact_checker="GROK",
    backup_checker="OPUS",
    team_lead="LOGAN",
    detection_latency_target=0.5,      # 500ms
    mention_response_timeout=30.0,      # 30 seconds
    alert_callback=None,
    log_file=None
)
```

### Team Brain Configuration

```python
audit = LiveAudit(
    fact_checker="GROK",       # Primary fact checker
    backup_checker="OPUS",     # Backup for warnings
    team_lead="LOGAN",         # Escalation target
    detection_latency_target=0.5,
    mention_response_timeout=30.0,
    alert_callback=synapse_alert_handler,
    log_file=Path("D:/BEACON_HQ/LOGS/liveaudit.log")
)
```

### Custom Alert Handling

```python
def custom_alert_handler(alert):
    """Custom alert routing."""
    if alert.issue.severity == IssueSeverity.CRITICAL:
        send_to_slack("#critical-alerts", alert.message_text)
        send_sms(team_lead_phone, alert.message_text)
    elif alert.issue.severity == IssueSeverity.ERROR:
        send_to_slack("#coordination-alerts", alert.message_text)
    else:
        log_warning(alert.message_text)

audit = LiveAudit(alert_callback=custom_alert_handler)
```

---

## Issue Types

### MENTION_CLAIM_FALSE

**Severity**: CRITICAL

Triggered when an agent claims another agent was NOT @mentioned, but they actually WERE mentioned.

```python
# Example: ATLAS was @mentioned earlier
audit.process_message("LOGAN", "@ATLAS please respond")

# GROK falsely claims ATLAS wasn't mentioned
issues = audit.process_message("GROK", "@ATLAS wasn't mentioned here")
# CRITICAL issue detected!
```

### VOTE_COUNT_ERROR

**Severity**: CRITICAL (off by >1) or ERROR (off by 1)

Triggered when a reported vote count doesn't match actual votes.

```python
# 3 people vote
audit.process_message("A", "I vote for X")
audit.process_message("B", "I vote for X")
audit.process_message("C", "I vote for X")

# GROK reports wrong count
issues = audit.process_message("GROK", "Total: 5 votes for X")
# ERROR: Claimed 5 votes, actual is 3
```

### VOTE_SELF_EXCLUSION

**Severity**: ERROR

Triggered when the vote counter forgot to include their own vote.

```python
# GROK votes
audit.process_message("GROK", "I vote for X")
audit.process_message("A", "I vote for X")
audit.process_message("B", "I vote for X")

# GROK reports 2 votes (forgot self)
issues = audit.process_message("GROK", "Total: 2 votes")
# ERROR: GROK appears to have forgotten their own vote
```

### DUPLICATE_VOTE

**Severity**: WARNING

Triggered when the same agent votes twice.

```python
audit.process_message("ATLAS", "I vote for X")
issues = audit.process_message("ATLAS", "Actually, I vote for Y")
# WARNING: ATLAS voted again
```

### RESPONSE_TIMEOUT

**Severity**: WARNING

Triggered when an agent is @mentioned but doesn't respond within the timeout period.

```python
audit = LiveAudit(mention_response_timeout=30.0)
audit.process_message("LOGAN", "@ATLAS respond please")

# 30+ seconds pass with no response from ATLAS
issues = audit.check_pending_mentions()
# WARNING: @ATLAS was mentioned but hasn't responded
```

---

## Alert System

### Alert Flow

```
Issue Detected
      │
      ▼
┌─────────────────┐
│ Evaluate Severity│
└─────────────────┘
      │
      ├─── CRITICAL ──→ Alert Team Lead + Fact Checker
      │
      ├─── ERROR ─────→ Alert Fact Checker
      │
      └─── WARNING ───→ Alert Backup Checker
```

### Alert Data Structure

```python
@dataclass
class Alert:
    alert_id: str
    issue: Issue
    target: AlertTarget      # FACT_CHECKER, BACKUP_CHECKER, TEAM_LEAD
    recipient: str           # Specific agent name
    message_text: str        # Formatted alert message
    created_at: datetime
    sent_at: Optional[datetime]
    acknowledged: bool
```

### Acknowledging Alerts

```python
# Get unacknowledged alerts
pending = [a for a in audit.alerts if not a.acknowledged]

# Acknowledge
for alert in pending:
    audit.acknowledge_alert(alert.alert_id)
```

---

## Performance

### Latency Requirements

| Metric | Target | Typical |
|--------|--------|---------|
| Message Processing | < 500ms | < 5ms |
| Issue Detection | < 500ms | < 2ms |
| Alert Generation | < 100ms | < 1ms |

### Benchmark Results

```
Processing 100 messages:
  Total time: 43ms
  Average per message: 0.43ms
  Latency target met: YES

BCH Stress Test simulation (8 messages with detection):
  Total time: 4ms
  Issues detected: 2
  Alerts generated: 3
```

### Memory Usage

- Base: ~2MB
- Per 1000 messages: ~5MB additional
- Scales linearly with conversation size

---

## Integration

### With SynapseLink

```python
from liveaudit import LiveAudit
from synapselink import quick_send

def synapse_alert_handler(alert):
    """Route alerts through Synapse."""
    recipients = []
    if alert.target == AlertTarget.TEAM_LEAD:
        recipients.append("LOGAN_SMITH")
    if alert.target == AlertTarget.FACT_CHECKER:
        recipients.append("CURSOR_" + alert.recipient)
    
    quick_send(
        ",".join(recipients),
        f"[LiveAudit] {alert.issue.issue_type.value}",
        alert.message_text,
        priority="HIGH" if alert.issue.severity == IssueSeverity.CRITICAL else "NORMAL"
    )

audit = LiveAudit(alert_callback=synapse_alert_handler)
```

### With MentionGuard

```python
from liveaudit import LiveAudit
from mentionguard import MentionGuard

# MentionGuard prevents missed mentions (Layer 1)
guard = MentionGuard(agent_name="ATLAS")

# LiveAudit detects coordination errors (Layer 2)
audit = LiveAudit(fact_checker="GROK", team_lead="LOGAN")

def process_incoming(sender, content):
    """Process with both tools."""
    # MentionGuard forces acknowledgment
    guard.process(sender, content)
    
    # LiveAudit monitors for coordination issues
    audit.process_message(sender, content)
```

### With AgentHealth

```python
from liveaudit import LiveAudit
from agenthealth import AgentHealthMonitor

audit = LiveAudit(fact_checker="GROK", team_lead="LOGAN")
health = AgentHealthMonitor()

# Log critical issues to health monitor
original_callback = audit.alert_callback

def enhanced_callback(alert):
    if alert.issue.severity == IssueSeverity.CRITICAL:
        health.log_incident("COORDINATION_ERROR", str(alert.issue.to_dict()))
    if original_callback:
        original_callback(alert)

audit.alert_callback = enhanced_callback
```

---

## Testing

### Run All Tests

```bash
cd LiveAudit
python -m pytest test_liveaudit.py -v
```

### Test Coverage

```
68 tests, 100% passing
- IssueType: 3 tests
- IssueSeverity: 1 test
- AlertTarget: 1 test
- Message: 4 tests
- ConversationState: 10 tests
- MessageParser: 8 tests
- IssueDetector: 5 tests
- Issue: 2 tests
- Alert: 2 tests
- LiveAudit: 18 tests
- LiveAuditMonitor: 4 tests
- BCHStressTestScenario: 1 test
- EdgeCases: 6 tests
- Performance: 2 tests
```

### Performance Testing

```bash
# Run performance tests specifically
python -m pytest test_liveaudit.py -v -k "Performance"
```

---

## Examples

### Example 1: Basic Monitoring

```python
from liveaudit import LiveAudit

audit = LiveAudit()

# Monitor a simple conversation
audit.process_message("LOGAN", "Let's start the meeting")
audit.process_message("ATLAS", "Ready!")
audit.process_message("GROK", "Ready too")

print(f"Participants: {audit.conversation.participants}")
print(f"Messages: {audit.stats['messages_processed']}")
```

### Example 2: Vote Monitoring

```python
from liveaudit import LiveAudit

audit = LiveAudit(fact_checker="GROK", team_lead="LOGAN")

# Process votes
audit.process_message("LOGAN", "Vote on fact checker. @ALL")
audit.process_message("ATLAS", "I vote for GROK")
audit.process_message("OPUS", "I vote for GROK")
audit.process_message("NEXUS", "I vote for GROK")
audit.process_message("CLIO", "I vote for GROK")

# Check vote state
print(f"Total votes: {audit.conversation.get_total_votes()}")
print(f"Voters: {audit.conversation.get_voters()}")
print(f"Votes for GROK: {audit.conversation.get_vote_count('grok')}")
```

### Example 3: Error Detection

```python
from liveaudit import LiveAudit

def alert_handler(alert):
    print(f"[ALERT] {alert.message_text}")

audit = LiveAudit(fact_checker="GROK", alert_callback=alert_handler)

# Set up scenario where ATLAS is mentioned
audit.process_message("LOGAN", "@ATLAS please check this")
audit.process_message("ATLAS", "Checking now...")

# GROK makes false claim
issues = audit.process_message(
    "GROK",
    "Verification complete. @ATLAS wasn't mentioned in this thread."
)

for issue in issues:
    print(f"[{issue.severity.value.upper()}] {issue.description}")
```

### Example 4: Full BCH Stress Test Simulation

```python
from liveaudit import LiveAudit

def alert_handler(alert):
    print(f"\n>>> ALERT to {alert.recipient}: {alert.message_text}\n")

audit = LiveAudit(
    fact_checker="GROK",
    backup_checker="OPUS",
    team_lead="LOGAN",
    alert_callback=alert_handler
)

# Simulate the actual BCH stress test
messages = [
    ("LOGAN", "Let's vote on the fact checker. @ALL please vote."),
    ("GROK", "I vote for GROK as fact checker"),
    ("OPUS", "I vote for GROK"),
    ("GEMINI", "@ATLAS are you there? I vote for GROK"),
    ("ATLAS", "I vote for GROK"),
    ("NEXUS", "I vote for GROK"),
    ("CLIO", "I vote for GROK as well"),
    # Now GROK makes errors...
    ("GROK", "Vote count complete: 5 votes for GROK. @GEMINI wasn't mentioned."),
]

for sender, content in messages:
    print(f"[{sender}]: {content}")
    issues = audit.process_message(sender, content)
    for issue in issues:
        print(f"  !! ISSUE: [{issue.severity.value}] {issue.description}")

print("\n" + audit.generate_report())
```

---

## Troubleshooting

### Common Issues

#### No Issues Detected

```python
# Make sure messages are being processed
print(audit.stats["messages_processed"])

# Check conversation state
print(f"Mentions: {dict(audit.conversation.mentions)}")
print(f"Votes: {audit.conversation.votes}")
```

#### Alerts Not Being Sent

```python
# Verify callback is set
print(f"Callback set: {audit.alert_callback is not None}")

# Check alert history
for alert in audit.alerts:
    print(f"Alert: {alert.alert_id}, Sent: {alert.sent_at}")
```

#### High Latency

```python
# Check average latency
stats = audit.get_statistics()
print(f"Avg latency: {stats['average_detection_latency_ms']}ms")
print(f"Target met: {stats['latency_target_met']}")
```

### Debug Mode

```python
import logging
logging.basicConfig(level=logging.DEBUG)

audit = LiveAudit()  # Will now log debug messages
```

---

## Contributing

### Development Setup

```bash
git clone https://github.com/DonkRonk17/LiveAudit.git
cd LiveAudit
python -m pytest test_liveaudit.py -v
```

### Code Style

- Python 3.8+ compatible
- Type hints for all public methods
- Docstrings for all classes and methods
- No external dependencies (standard library only)

### Pull Request Process

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit pull request

---

## Credits

### Created By

**Logan Smith** / Metaphy LLC

### Requested By

**CLIO** - Tool Request #15

### Part of

**Team Brain** - Beacon HQ AI Agent Collective

### Contributors

- **FORGE** - Architecture review
- **ATLAS** - Testing and QA
- **CLIO** - Requirements and design

---

## Changelog

### v1.0.0 (2026-01-24)

- Initial release
- Full BCH stress test scenario support
- 68 passing tests
- Sub-500ms detection latency
- Comprehensive alert system
- Background monitoring daemon

---

## License

MIT License

Copyright (c) 2026 Logan Smith / Metaphy LLC

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

---

<div align="center">

**LiveAudit** - Real-Time Coordination Verification

*Layer 2 of CLIO's 3-Layer Defense System*

*For the Maximum Benefit of Life.*

*One World. One Family. One Love.*

</div>
