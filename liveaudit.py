#!/usr/bin/env python3
"""
LiveAudit - Real-Time Coordination Verification

Continuous auditing DURING conversation with immediate alerts for detected issues.
Part of CLIO's 3-layer defense system (Layer 2: Detection - Real-time).

Problem Solved:
During BCH Mobile Stress Test, 5/7 agents saw CLIO's missed @mention error but
didn't speak up until Logan asked. Errors propagated unchecked during conversation.
Post-hoc analysis catches errors, but not during conversation when they matter.

This tool enables real-time error detection and immediate correction.

Author: Logan Smith / Metaphy LLC
License: MIT
Requested by: CLIO (Tool Request #15)
"""

import json
import re
import logging
import hashlib
import asyncio
import time
from datetime import datetime, timedelta
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional, Callable, Any, Set, Tuple
from enum import Enum
from pathlib import Path
from collections import defaultdict
import threading
import queue

__version__ = "1.0.0"
__author__ = "Logan Smith"


class IssueType(Enum):
    """Types of issues that can be detected."""
    MENTION_CLAIM_FALSE = "mention_claim_false"       # Claimed not mentioned when WAS
    MENTION_CLAIM_UNVERIFIED = "mention_claim_unverified"  # Claimed mentioned but can't verify
    VOTE_COUNT_ERROR = "vote_count_error"             # Vote count doesn't match
    VOTE_SELF_EXCLUSION = "vote_self_exclusion"       # Voter forgot to count self
    FACT_CONTRADICTION = "fact_contradiction"         # Claim contradicts previous fact
    CLAIM_UNSUBSTANTIATED = "claim_unsubstantiated"   # Claim without evidence
    DUPLICATE_VOTE = "duplicate_vote"                 # Same agent voted twice
    MISSED_MENTION = "missed_mention"                 # Agent was mentioned but didn't respond
    RESPONSE_TIMEOUT = "response_timeout"             # Agent took too long to respond


class IssueSeverity(Enum):
    """Severity levels for detected issues."""
    INFO = "info"           # Informational, no action needed
    WARNING = "warning"     # Potential issue, monitor
    ERROR = "error"         # Definite issue, alert fact checker
    CRITICAL = "critical"   # Major issue, alert team lead


class AlertTarget(Enum):
    """Who should receive the alert."""
    FACT_CHECKER = "fact_checker"
    BACKUP_CHECKER = "backup_checker"
    TEAM_LEAD = "team_lead"
    ALL_AGENTS = "all_agents"


@dataclass
class Message:
    """Represents a message in the conversation."""
    message_id: str
    sender: str
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    mentions: List[str] = field(default_factory=list)
    is_vote: bool = False
    vote_target: Optional[str] = None
    claims: List[Dict] = field(default_factory=list)
    
    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return {
            "message_id": self.message_id,
            "sender": self.sender,
            "content": self.content,
            "timestamp": self.timestamp.isoformat(),
            "mentions": self.mentions,
            "is_vote": self.is_vote,
            "vote_target": self.vote_target,
            "claims": self.claims
        }


@dataclass
class Issue:
    """Represents a detected issue."""
    issue_id: str
    issue_type: IssueType
    severity: IssueSeverity
    message: Message
    description: str
    evidence: Dict[str, Any] = field(default_factory=dict)
    detected_at: datetime = field(default_factory=datetime.now)
    alerted: bool = False
    resolved: bool = False
    
    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return {
            "issue_id": self.issue_id,
            "issue_type": self.issue_type.value,
            "severity": self.severity.value,
            "message": self.message.to_dict(),
            "description": self.description,
            "evidence": self.evidence,
            "detected_at": self.detected_at.isoformat(),
            "alerted": self.alerted,
            "resolved": self.resolved
        }


@dataclass
class Alert:
    """Alert to be sent to fact checker or team lead."""
    alert_id: str
    issue: Issue
    target: AlertTarget
    recipient: str
    message_text: str
    created_at: datetime = field(default_factory=datetime.now)
    sent_at: Optional[datetime] = None
    acknowledged: bool = False
    
    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return {
            "alert_id": self.alert_id,
            "issue": self.issue.to_dict(),
            "target": self.target.value,
            "recipient": self.recipient,
            "message_text": self.message_text,
            "created_at": self.created_at.isoformat(),
            "sent_at": self.sent_at.isoformat() if self.sent_at else None,
            "acknowledged": self.acknowledged
        }


class ConversationState:
    """Maintains live state of the conversation."""
    
    def __init__(self):
        """Initialize conversation state."""
        self.messages: List[Message] = []
        self.mentions: Dict[str, List[str]] = defaultdict(list)  # agent -> list of message_ids where mentioned
        self.votes: Dict[str, str] = {}  # voter -> who they voted for
        self.vote_counts: Dict[str, int] = defaultdict(int)  # target -> vote count
        self.claims: List[Dict] = []  # all claims made
        self.participants: Set[str] = set()
        self.pending_mentions: Dict[str, datetime] = {}  # agent -> when mentioned (awaiting response)
        
        self.logger = logging.getLogger(__name__)
    
    def add_message(self, message: Message) -> None:
        """Add a message to the conversation state."""
        self.messages.append(message)
        self.participants.add(message.sender)
        
        # Track mentions
        for mentioned in message.mentions:
            self.mentions[mentioned.lower()].append(message.message_id)
            # Add to pending mentions if not the sender
            if mentioned.lower() != message.sender.lower():
                self.pending_mentions[mentioned.lower()] = message.timestamp
        
        # If sender was mentioned earlier, they've responded
        sender_lower = message.sender.lower()
        if sender_lower in self.pending_mentions:
            del self.pending_mentions[sender_lower]
        
        # Track votes
        if message.is_vote and message.vote_target:
            self.votes[message.sender] = message.vote_target
            self.vote_counts[message.vote_target] += 1
        
        # Track claims
        self.claims.extend(message.claims)
    
    def was_mentioned(self, agent: str) -> bool:
        """Check if an agent was @mentioned."""
        return len(self.mentions.get(agent.lower(), [])) > 0
    
    def get_mention_count(self, agent: str) -> int:
        """Get number of times an agent was mentioned."""
        return len(self.mentions.get(agent.lower(), []))
    
    def get_vote_count(self, target: Optional[str] = None) -> int:
        """Get total vote count or for a specific target."""
        if target:
            return self.vote_counts.get(target, 0)
        return sum(self.vote_counts.values())
    
    def get_total_votes(self) -> int:
        """Get total number of votes cast."""
        return len(self.votes)
    
    def get_voters(self) -> List[str]:
        """Get list of agents who have voted."""
        return list(self.votes.keys())
    
    def agent_voted(self, agent: str) -> bool:
        """Check if an agent has voted."""
        return agent in self.votes
    
    def get_pending_mentions(self, timeout_seconds: float = 30.0) -> List[str]:
        """Get agents who were mentioned but haven't responded."""
        now = datetime.now()
        pending = []
        for agent, mention_time in self.pending_mentions.items():
            if (now - mention_time).total_seconds() > timeout_seconds:
                pending.append(agent)
        return pending
    
    def clear(self) -> None:
        """Clear all conversation state."""
        self.messages.clear()
        self.mentions.clear()
        self.votes.clear()
        self.vote_counts.clear()
        self.claims.clear()
        self.participants.clear()
        self.pending_mentions.clear()


class MessageParser:
    """Parses raw messages to extract structured information."""
    
    MENTION_PATTERN = r'@(\w+)'
    VOTE_PATTERNS = [
        r'i\s+vote\s+(?:for\s+)?(\w+)',
        r'my\s+vote[:\s]+(\w+)',
        r'\+1\s+(?:for\s+)?(\w+)',
        r'voting\s+(?:for\s+)?(\w+)',
    ]
    
    MENTION_CLAIM_PATTERNS = [
        (r'@(\w+)\s+was\s+(?:not\s+)?mentioned', 'mention_verification'),
        (r'(\w+)\s+wasn\'t\s+(?:@)?mentioned', 'not_mentioned_claim'),
        (r'no\s+(?:@)?mention\s+(?:of|for)\s+@?(\w+)', 'not_mentioned_claim'),
        (r'i\s+wasn\'t\s+(?:@)?mentioned', 'self_not_mentioned'),
    ]
    
    VOTE_COUNT_PATTERN = r'(\d+)\s*votes?'
    
    def __init__(self):
        """Initialize the parser."""
        self.logger = logging.getLogger(__name__)
    
    def parse(self, sender: str, content: str, message_id: Optional[str] = None) -> Message:
        """
        Parse a raw message into a structured Message object.
        
        Args:
            sender: Who sent the message
            content: Message content
            message_id: Optional message ID
            
        Returns:
            Structured Message object
        """
        if not message_id:
            message_id = hashlib.md5(
                f"{sender}:{content}:{datetime.now().isoformat()}".encode()
            ).hexdigest()[:12]
        
        # Extract mentions
        mentions = re.findall(self.MENTION_PATTERN, content, re.IGNORECASE)
        mentions = [m.lower() for m in mentions]
        
        # Check for votes
        is_vote = False
        vote_target = None
        content_lower = content.lower()
        
        for pattern in self.VOTE_PATTERNS:
            match = re.search(pattern, content_lower)
            if match:
                is_vote = True
                vote_target = match.group(1)
                break
        
        # Extract claims
        claims = self._extract_claims(sender, content)
        
        return Message(
            message_id=message_id,
            sender=sender,
            content=content,
            mentions=mentions,
            is_vote=is_vote,
            vote_target=vote_target,
            claims=claims
        )
    
    def _extract_claims(self, sender: str, content: str) -> List[Dict]:
        """Extract claims from message content."""
        claims = []
        content_lower = content.lower()
        
        # Check for mention claims
        for pattern, claim_type in self.MENTION_CLAIM_PATTERNS:
            matches = re.findall(pattern, content_lower)
            for match in matches:
                if claim_type == 'self_not_mentioned':
                    agent = sender
                    was_mentioned = False
                elif claim_type == 'not_mentioned_claim':
                    agent = match
                    was_mentioned = False
                else:
                    agent = match
                    was_mentioned = 'not' not in content_lower[:content_lower.find(match)]
                
                claims.append({
                    "type": "mention_claim",
                    "agent": agent,
                    "claimed_mentioned": was_mentioned,
                    "claimant": sender
                })
        
        # Check for vote count claims
        vote_matches = re.findall(self.VOTE_COUNT_PATTERN, content_lower)
        for count_str in vote_matches:
            claims.append({
                "type": "vote_count_claim",
                "claimed_count": int(count_str),
                "claimant": sender
            })
        
        return claims


class IssueDetector:
    """Detects issues in the conversation."""
    
    def __init__(self, conversation: ConversationState):
        """
        Initialize the detector.
        
        Args:
            conversation: ConversationState to analyze
        """
        self.conversation = conversation
        self.logger = logging.getLogger(__name__)
    
    def detect_issues(self, message: Message) -> List[Issue]:
        """
        Detect all issues related to a new message.
        
        Args:
            message: The new message to analyze
            
        Returns:
            List of detected issues
        """
        issues = []
        
        # Check mention claims
        issues.extend(self._check_mention_claims(message))
        
        # Check vote count claims
        issues.extend(self._check_vote_count_claims(message))
        
        # Check for duplicate votes
        issues.extend(self._check_duplicate_votes(message))
        
        # Check for vote self-exclusion
        issues.extend(self._check_vote_self_exclusion(message))
        
        return issues
    
    def _generate_issue_id(self, issue_type: str, message_id: str) -> str:
        """Generate unique issue ID."""
        return hashlib.md5(
            f"{issue_type}:{message_id}:{datetime.now().isoformat()}".encode()
        ).hexdigest()[:12]
    
    def _check_mention_claims(self, message: Message) -> List[Issue]:
        """Check for false mention claims."""
        issues = []
        
        for claim in message.claims:
            if claim.get("type") != "mention_claim":
                continue
            
            agent = claim.get("agent", "").lower()
            claimed_mentioned = claim.get("claimed_mentioned", True)
            
            # Get ground truth
            actually_mentioned = self.conversation.was_mentioned(agent)
            
            # Check for discrepancy
            if claimed_mentioned != actually_mentioned:
                if not claimed_mentioned and actually_mentioned:
                    # Critical: claimed NOT mentioned when ACTUALLY WAS
                    issues.append(Issue(
                        issue_id=self._generate_issue_id("mention_false", message.message_id),
                        issue_type=IssueType.MENTION_CLAIM_FALSE,
                        severity=IssueSeverity.CRITICAL,
                        message=message,
                        description=f"{message.sender} claimed @{agent} was NOT mentioned, but @{agent} WAS mentioned {self.conversation.get_mention_count(agent)} times",
                        evidence={
                            "agent": agent,
                            "claimed_mentioned": claimed_mentioned,
                            "actually_mentioned": actually_mentioned,
                            "mention_count": self.conversation.get_mention_count(agent),
                            "mention_messages": self.conversation.mentions.get(agent.lower(), [])
                        }
                    ))
                elif claimed_mentioned and not actually_mentioned:
                    # Warning: claimed mentioned when wasn't
                    issues.append(Issue(
                        issue_id=self._generate_issue_id("mention_unverified", message.message_id),
                        issue_type=IssueType.MENTION_CLAIM_UNVERIFIED,
                        severity=IssueSeverity.WARNING,
                        message=message,
                        description=f"{message.sender} claimed @{agent} was mentioned, but no @mention found in conversation",
                        evidence={
                            "agent": agent,
                            "claimed_mentioned": claimed_mentioned,
                            "actually_mentioned": actually_mentioned
                        }
                    ))
        
        return issues
    
    def _check_vote_count_claims(self, message: Message) -> List[Issue]:
        """Check for incorrect vote count claims."""
        issues = []
        
        for claim in message.claims:
            if claim.get("type") != "vote_count_claim":
                continue
            
            claimed_count = claim.get("claimed_count", 0)
            actual_count = self.conversation.get_total_votes()
            
            if claimed_count != actual_count:
                diff = abs(claimed_count - actual_count)
                severity = IssueSeverity.CRITICAL if diff > 1 else IssueSeverity.ERROR
                
                issues.append(Issue(
                    issue_id=self._generate_issue_id("vote_count", message.message_id),
                    issue_type=IssueType.VOTE_COUNT_ERROR,
                    severity=severity,
                    message=message,
                    description=f"{message.sender} claimed {claimed_count} votes, but actual count is {actual_count} (off by {diff})",
                    evidence={
                        "claimed_count": claimed_count,
                        "actual_count": actual_count,
                        "difference": diff,
                        "voters": self.conversation.get_voters()
                    }
                ))
        
        return issues
    
    def _check_duplicate_votes(self, message: Message) -> List[Issue]:
        """Check if someone voted twice."""
        issues = []
        
        if message.is_vote:
            # Check if this sender already voted (before this message was added)
            # We need to check the state BEFORE this message
            previous_messages = [m for m in self.conversation.messages if m.message_id != message.message_id]
            for prev in previous_messages:
                if prev.sender == message.sender and prev.is_vote:
                    issues.append(Issue(
                        issue_id=self._generate_issue_id("duplicate_vote", message.message_id),
                        issue_type=IssueType.DUPLICATE_VOTE,
                        severity=IssueSeverity.WARNING,
                        message=message,
                        description=f"{message.sender} voted again (previously voted for {prev.vote_target})",
                        evidence={
                            "previous_vote": prev.vote_target,
                            "new_vote": message.vote_target,
                            "previous_message_id": prev.message_id
                        }
                    ))
                    break
        
        return issues
    
    def _check_vote_self_exclusion(self, message: Message) -> List[Issue]:
        """Check if vote counter excluded themselves."""
        issues = []
        
        for claim in message.claims:
            if claim.get("type") != "vote_count_claim":
                continue
            
            claimed_count = claim.get("claimed_count", 0)
            actual_count = self.conversation.get_total_votes()
            
            # Check if off by exactly 1 and the claimant voted
            if claimed_count == actual_count - 1:
                if self.conversation.agent_voted(message.sender):
                    issues.append(Issue(
                        issue_id=self._generate_issue_id("self_exclusion", message.message_id),
                        issue_type=IssueType.VOTE_SELF_EXCLUSION,
                        severity=IssueSeverity.ERROR,
                        message=message,
                        description=f"{message.sender} appears to have forgotten to count their own vote (claimed {claimed_count}, but they voted too, making it {actual_count})",
                        evidence={
                            "claimed_count": claimed_count,
                            "actual_count": actual_count,
                            "sender_voted_for": self.conversation.votes.get(message.sender)
                        }
                    ))
        
        return issues


class LiveAudit:
    """
    Main class for real-time coordination verification.
    
    Monitors conversation in real-time, detects issues as they occur,
    and alerts fact checkers and team leads immediately.
    """
    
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
        self.fact_checker = fact_checker
        self.backup_checker = backup_checker
        self.team_lead = team_lead
        self.detection_latency_target = detection_latency_target
        self.mention_response_timeout = mention_response_timeout
        self.alert_callback = alert_callback
        
        self.conversation = ConversationState()
        self.parser = MessageParser()
        self.detector = IssueDetector(self.conversation)
        
        # Storage
        self.issues: List[Issue] = []
        self.alerts: List[Alert] = []
        
        # Metrics
        self.stats = {
            "messages_processed": 0,
            "issues_detected": 0,
            "alerts_sent": 0,
            "critical_issues": 0,
            "average_detection_latency_ms": 0.0,
            "latency_measurements": [],
        }
        
        # Setup logging
        self._setup_logging(log_file)
        self.logger = logging.getLogger(__name__)
    
    def _setup_logging(self, log_file: Optional[Path]) -> None:
        """Set up logging configuration."""
        logger = logging.getLogger(__name__)
        logger.setLevel(logging.DEBUG)
        
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        
        # Console handler
        if not logger.handlers:
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.INFO)
            console_handler.setFormatter(formatter)
            logger.addHandler(console_handler)
        
        # File handler
        if log_file:
            file_handler = logging.FileHandler(log_file)
            file_handler.setLevel(logging.DEBUG)
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
    
    def process_message(self, sender: str, content: str, 
                       message_id: Optional[str] = None) -> List[Issue]:
        """
        Process a single message and detect issues.
        
        Args:
            sender: Who sent the message
            content: Message content
            message_id: Optional message ID
            
        Returns:
            List of issues detected
        """
        start_time = time.perf_counter()
        
        # Parse the message
        message = self.parser.parse(sender, content, message_id)
        
        # Add to conversation state
        self.conversation.add_message(message)
        
        # Detect issues
        issues = self.detector.detect_issues(message)
        
        # Store issues
        self.issues.extend(issues)
        
        # Update stats
        self.stats["messages_processed"] += 1
        self.stats["issues_detected"] += len(issues)
        
        # Measure latency
        latency_ms = (time.perf_counter() - start_time) * 1000
        self.stats["latency_measurements"].append(latency_ms)
        self.stats["average_detection_latency_ms"] = (
            sum(self.stats["latency_measurements"]) / 
            len(self.stats["latency_measurements"])
        )
        
        self.logger.info(
            f"Processed message from {sender} in {latency_ms:.2f}ms, "
            f"detected {len(issues)} issues"
        )
        
        # Generate alerts for issues
        for issue in issues:
            self._handle_issue(issue)
        
        return issues
    
    def _handle_issue(self, issue: Issue) -> None:
        """Handle a detected issue by creating and sending alerts."""
        if issue.severity == IssueSeverity.CRITICAL:
            self.stats["critical_issues"] += 1
            # Alert team lead and fact checker
            self._create_and_send_alert(issue, AlertTarget.TEAM_LEAD, self.team_lead)
            self._create_and_send_alert(issue, AlertTarget.FACT_CHECKER, self.fact_checker)
        
        elif issue.severity == IssueSeverity.ERROR:
            # Alert fact checker
            self._create_and_send_alert(issue, AlertTarget.FACT_CHECKER, self.fact_checker)
        
        elif issue.severity == IssueSeverity.WARNING:
            # Alert backup checker for review
            self._create_and_send_alert(issue, AlertTarget.BACKUP_CHECKER, self.backup_checker)
        
        issue.alerted = True
    
    def _create_and_send_alert(self, issue: Issue, target: AlertTarget, 
                                recipient: str) -> Alert:
        """Create and send an alert."""
        alert_id = hashlib.md5(
            f"{issue.issue_id}:{target.value}:{recipient}".encode()
        ).hexdigest()[:12]
        
        # Generate alert message
        message_text = self._format_alert_message(issue)
        
        alert = Alert(
            alert_id=alert_id,
            issue=issue,
            target=target,
            recipient=recipient,
            message_text=message_text
        )
        
        self.alerts.append(alert)
        self._send_alert(alert)
        
        return alert
    
    def _format_alert_message(self, issue: Issue) -> str:
        """Format an alert message."""
        severity_emoji = {
            IssueSeverity.CRITICAL: "[CRITICAL]",
            IssueSeverity.ERROR: "[ERROR]",
            IssueSeverity.WARNING: "[WARNING]",
            IssueSeverity.INFO: "[INFO]"
        }
        
        return (
            f"{severity_emoji.get(issue.severity, '[ALERT]')} "
            f"LiveAudit detected: {issue.description}"
        )
    
    def _send_alert(self, alert: Alert) -> None:
        """Send an alert."""
        alert.sent_at = datetime.now()
        self.stats["alerts_sent"] += 1
        
        self.logger.warning(
            f"ALERT to {alert.recipient} ({alert.target.value}): "
            f"{alert.message_text}"
        )
        
        if self.alert_callback:
            try:
                self.alert_callback(alert)
            except Exception as e:
                self.logger.error(f"Alert callback error: {e}")
    
    def check_pending_mentions(self) -> List[Issue]:
        """
        Check for agents who were mentioned but haven't responded.
        
        Returns:
            List of timeout issues
        """
        issues = []
        pending = self.conversation.get_pending_mentions(self.mention_response_timeout)
        
        for agent in pending:
            issue_id = hashlib.md5(
                f"timeout:{agent}:{datetime.now().isoformat()}".encode()
            ).hexdigest()[:12]
            
            issue = Issue(
                issue_id=issue_id,
                issue_type=IssueType.RESPONSE_TIMEOUT,
                severity=IssueSeverity.WARNING,
                message=Message(
                    message_id="system",
                    sender="SYSTEM",
                    content=f"Timeout check for {agent}"
                ),
                description=f"@{agent} was mentioned but hasn't responded in {self.mention_response_timeout}s",
                evidence={
                    "agent": agent,
                    "timeout_seconds": self.mention_response_timeout
                }
            )
            
            issues.append(issue)
            self.issues.append(issue)
            self._handle_issue(issue)
        
        return issues
    
    def acknowledge_alert(self, alert_id: str) -> bool:
        """
        Acknowledge an alert.
        
        Args:
            alert_id: ID of the alert
            
        Returns:
            True if acknowledged, False if not found
        """
        for alert in self.alerts:
            if alert.alert_id == alert_id:
                alert.acknowledged = True
                self.logger.info(f"Alert {alert_id} acknowledged")
                return True
        return False
    
    def resolve_issue(self, issue_id: str) -> bool:
        """
        Mark an issue as resolved.
        
        Args:
            issue_id: ID of the issue
            
        Returns:
            True if resolved, False if not found
        """
        for issue in self.issues:
            if issue.issue_id == issue_id:
                issue.resolved = True
                self.logger.info(f"Issue {issue_id} resolved")
                return True
        return False
    
    def get_unresolved_issues(self) -> List[Issue]:
        """Get all unresolved issues."""
        return [i for i in self.issues if not i.resolved]
    
    def get_critical_issues(self) -> List[Issue]:
        """Get all critical issues."""
        return [i for i in self.issues if i.severity == IssueSeverity.CRITICAL]
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get audit statistics."""
        stats = self.stats.copy()
        stats["total_issues"] = len(self.issues)
        stats["unresolved_issues"] = len(self.get_unresolved_issues())
        stats["critical_unresolved"] = len([
            i for i in self.get_unresolved_issues() 
            if i.severity == IssueSeverity.CRITICAL
        ])
        stats["total_alerts"] = len(self.alerts)
        stats["pending_alerts"] = len([a for a in self.alerts if not a.acknowledged])
        stats["latency_target_met"] = (
            stats["average_detection_latency_ms"] < self.detection_latency_target * 1000
        )
        return stats
    
    def generate_report(self) -> str:
        """Generate an audit report."""
        stats = self.get_statistics()
        
        report = [
            "=" * 60,
            "LIVEAUDIT REAL-TIME VERIFICATION REPORT",
            "=" * 60,
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "CONFIGURATION",
            "-" * 40,
            f"Fact Checker: {self.fact_checker}",
            f"Backup Checker: {self.backup_checker}",
            f"Team Lead: {self.team_lead}",
            f"Detection Latency Target: {self.detection_latency_target * 1000:.0f}ms",
            "",
            "STATISTICS",
            "-" * 40,
            f"Messages Processed: {stats['messages_processed']}",
            f"Issues Detected: {stats['issues_detected']}",
            f"Critical Issues: {stats['critical_issues']}",
            f"Alerts Sent: {stats['alerts_sent']}",
            f"Avg Detection Latency: {stats['average_detection_latency_ms']:.2f}ms",
            f"Latency Target Met: {'Yes' if stats['latency_target_met'] else 'No'}",
            "",
            "CURRENT STATUS",
            "-" * 40,
            f"Unresolved Issues: {stats['unresolved_issues']}",
            f"Critical Unresolved: {stats['critical_unresolved']}",
            f"Pending Alerts: {stats['pending_alerts']}",
        ]
        
        # List recent issues
        if self.issues:
            report.extend([
                "",
                "RECENT ISSUES",
                "-" * 40,
            ])
            for issue in self.issues[-5:]:
                status = "RESOLVED" if issue.resolved else "OPEN"
                report.append(
                    f"  [{issue.severity.value.upper()}] {issue.issue_type.value} - {status}"
                )
                report.append(f"    {issue.description}")
                report.append("")
        
        report.append("=" * 60)
        return "\n".join(report)
    
    def export_json(self, filepath: Path) -> None:
        """Export audit data to JSON."""
        data = {
            "config": {
                "fact_checker": self.fact_checker,
                "backup_checker": self.backup_checker,
                "team_lead": self.team_lead,
                "detection_latency_target": self.detection_latency_target,
            },
            "statistics": self.get_statistics(),
            "issues": [i.to_dict() for i in self.issues],
            "alerts": [a.to_dict() for a in self.alerts],
            "conversation_state": {
                "message_count": len(self.conversation.messages),
                "participants": list(self.conversation.participants),
                "total_votes": self.conversation.get_total_votes(),
            },
            "exported_at": datetime.now().isoformat()
        }
        
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        self.logger.info(f"Exported data to {filepath}")
    
    def reset(self) -> None:
        """Reset all state for a new session."""
        self.conversation.clear()
        self.issues.clear()
        self.alerts.clear()
        self.stats = {
            "messages_processed": 0,
            "issues_detected": 0,
            "alerts_sent": 0,
            "critical_issues": 0,
            "average_detection_latency_ms": 0.0,
            "latency_measurements": [],
        }
        self.logger.info("LiveAudit state reset")


class LiveAuditMonitor:
    """
    Background monitor for continuous live auditing.
    
    Processes messages from a queue in real-time.
    """
    
    def __init__(self, audit: LiveAudit, check_interval: float = 1.0):
        """
        Initialize the monitor.
        
        Args:
            audit: LiveAudit instance to use
            check_interval: Seconds between pending mention checks
        """
        self.audit = audit
        self.check_interval = check_interval
        
        self._running = False
        self._message_queue: queue.Queue = queue.Queue()
        self._thread: Optional[threading.Thread] = None
        
        self.logger = logging.getLogger(__name__)
    
    def queue_message(self, sender: str, content: str, 
                     message_id: Optional[str] = None) -> None:
        """Queue a message for processing."""
        self._message_queue.put((sender, content, message_id))
    
    def start(self) -> None:
        """Start the monitor."""
        if self._running:
            return
        
        self._running = True
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._thread.start()
        self.logger.info("LiveAuditMonitor started")
    
    def stop(self) -> None:
        """Stop the monitor."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=5.0)
        self.logger.info("LiveAuditMonitor stopped")
    
    def _monitor_loop(self) -> None:
        """Main monitoring loop."""
        last_check = time.time()
        
        while self._running:
            # Process queued messages
            try:
                while True:
                    sender, content, message_id = self._message_queue.get_nowait()
                    self.audit.process_message(sender, content, message_id)
            except queue.Empty:
                pass
            
            # Periodic check for pending mentions
            if time.time() - last_check >= self.check_interval:
                self.audit.check_pending_mentions()
                last_check = time.time()
            
            time.sleep(0.01)  # Small sleep to prevent CPU spinning
    
    @property
    def is_running(self) -> bool:
        """Check if monitor is running."""
        return self._running


def main():
    """CLI entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="LiveAudit - Real-Time Coordination Verification"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Commands")
    
    # Demo command
    demo_parser = subparsers.add_parser("demo", help="Run demonstration")
    
    # Report command
    report_parser = subparsers.add_parser("report", help="Show report")
    
    args = parser.parse_args()
    
    if args.command == "demo":
        print("Running LiveAudit Demo...")
        print("=" * 60)
        
        # Create audit with alert callback
        def alert_handler(alert: Alert):
            print(f"\n>>> ALERT to {alert.recipient}: {alert.message_text}")
        
        audit = LiveAudit(
            fact_checker="GROK",
            backup_checker="OPUS",
            team_lead="LOGAN",
            alert_callback=alert_handler
        )
        
        # Simulate BCH stress test messages
        print("\nSimulating BCH Stress Test conversation...")
        print("-" * 60)
        
        messages = [
            ("LOGAN", "Let's vote on the fact checker. @ALL please vote."),
            ("GROK", "I vote for GROK as fact checker"),
            ("OPUS", "I vote for GROK"),
            ("GEMINI", "@ATLAS are you there? I vote for GROK"),
            ("ATLAS", "I vote for GROK"),
            ("NEXUS", "I vote for GROK"),
            ("CLIO", "I vote for GROK as well"),
            # Now GROK makes errors...
            ("GROK", "Vote count: 5 votes for GROK. @GEMINI wasn't mentioned."),
        ]
        
        for sender, content in messages:
            print(f"\n[{sender}]: {content}")
            issues = audit.process_message(sender, content)
            if issues:
                for issue in issues:
                    print(f"  !! Issue: [{issue.severity.value}] {issue.description}")
        
        print("\n" + "=" * 60)
        print(audit.generate_report())
    
    elif args.command == "report":
        audit = LiveAudit()
        print(audit.generate_report())
    
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
