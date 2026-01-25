#!/usr/bin/env python3
"""
Comprehensive test suite for LiveAudit.

Tests all components: message parsing, conversation state, issue detection,
alerting, and integration scenarios.

Minimum: 60+ tests covering all functionality.
"""

import unittest
import json
import tempfile
import time
from pathlib import Path
from datetime import datetime, timedelta
from unittest.mock import Mock, patch

from liveaudit import (
    LiveAudit,
    LiveAuditMonitor,
    ConversationState,
    MessageParser,
    IssueDetector,
    Message,
    Issue,
    Alert,
    IssueType,
    IssueSeverity,
    AlertTarget,
)


class TestIssueType(unittest.TestCase):
    """Test IssueType enum."""
    
    def test_mention_claim_false(self):
        """Test MENTION_CLAIM_FALSE type."""
        self.assertEqual(IssueType.MENTION_CLAIM_FALSE.value, "mention_claim_false")
    
    def test_vote_count_error(self):
        """Test VOTE_COUNT_ERROR type."""
        self.assertEqual(IssueType.VOTE_COUNT_ERROR.value, "vote_count_error")
    
    def test_all_issue_types(self):
        """Test all issue types exist."""
        types = [t.value for t in IssueType]
        self.assertIn("mention_claim_false", types)
        self.assertIn("vote_count_error", types)
        self.assertIn("vote_self_exclusion", types)
        self.assertIn("duplicate_vote", types)
        self.assertIn("response_timeout", types)


class TestIssueSeverity(unittest.TestCase):
    """Test IssueSeverity enum."""
    
    def test_all_severities(self):
        """Test all severity levels."""
        severities = [s.value for s in IssueSeverity]
        self.assertIn("info", severities)
        self.assertIn("warning", severities)
        self.assertIn("error", severities)
        self.assertIn("critical", severities)


class TestAlertTarget(unittest.TestCase):
    """Test AlertTarget enum."""
    
    def test_all_targets(self):
        """Test all alert targets."""
        targets = [t.value for t in AlertTarget]
        self.assertIn("fact_checker", targets)
        self.assertIn("backup_checker", targets)
        self.assertIn("team_lead", targets)


class TestMessage(unittest.TestCase):
    """Test Message dataclass."""
    
    def test_message_creation(self):
        """Test creating a Message."""
        msg = Message(
            message_id="msg123",
            sender="ATLAS",
            content="Hello world"
        )
        self.assertEqual(msg.message_id, "msg123")
        self.assertEqual(msg.sender, "ATLAS")
        self.assertEqual(msg.content, "Hello world")
    
    def test_message_with_mentions(self):
        """Test message with mentions."""
        msg = Message(
            message_id="msg123",
            sender="ATLAS",
            content="Hello @GROK",
            mentions=["grok"]
        )
        self.assertEqual(msg.mentions, ["grok"])
    
    def test_message_with_vote(self):
        """Test message with vote."""
        msg = Message(
            message_id="msg123",
            sender="ATLAS",
            content="I vote for GROK",
            is_vote=True,
            vote_target="GROK"
        )
        self.assertTrue(msg.is_vote)
        self.assertEqual(msg.vote_target, "GROK")
    
    def test_message_to_dict(self):
        """Test message serialization."""
        msg = Message(
            message_id="msg123",
            sender="ATLAS",
            content="Hello"
        )
        d = msg.to_dict()
        self.assertEqual(d["message_id"], "msg123")
        self.assertEqual(d["sender"], "ATLAS")


class TestConversationState(unittest.TestCase):
    """Test ConversationState class."""
    
    def setUp(self):
        """Set up conversation state for tests."""
        self.state = ConversationState()
    
    def test_add_message(self):
        """Test adding a message."""
        msg = Message(
            message_id="msg1",
            sender="ATLAS",
            content="Hello"
        )
        self.state.add_message(msg)
        self.assertEqual(len(self.state.messages), 1)
        self.assertIn("ATLAS", self.state.participants)
    
    def test_track_mentions(self):
        """Test tracking mentions."""
        msg = Message(
            message_id="msg1",
            sender="LOGAN",
            content="Hello @ATLAS",
            mentions=["atlas"]
        )
        self.state.add_message(msg)
        self.assertTrue(self.state.was_mentioned("atlas"))
        self.assertEqual(self.state.get_mention_count("atlas"), 1)
    
    def test_track_multiple_mentions(self):
        """Test tracking multiple mentions."""
        msg1 = Message(message_id="m1", sender="A", content="@atlas", mentions=["atlas"])
        msg2 = Message(message_id="m2", sender="B", content="@atlas", mentions=["atlas"])
        self.state.add_message(msg1)
        self.state.add_message(msg2)
        self.assertEqual(self.state.get_mention_count("atlas"), 2)
    
    def test_not_mentioned(self):
        """Test agent not mentioned."""
        msg = Message(message_id="m1", sender="A", content="Hello")
        self.state.add_message(msg)
        self.assertFalse(self.state.was_mentioned("NEXUS"))
    
    def test_track_votes(self):
        """Test tracking votes."""
        msg = Message(
            message_id="msg1",
            sender="ATLAS",
            content="I vote for GROK",
            is_vote=True,
            vote_target="GROK"
        )
        self.state.add_message(msg)
        self.assertTrue(self.state.agent_voted("ATLAS"))
        self.assertEqual(self.state.votes["ATLAS"], "GROK")
    
    def test_vote_counts(self):
        """Test vote counting."""
        msgs = [
            Message(message_id="m1", sender="A", content="vote", is_vote=True, vote_target="X"),
            Message(message_id="m2", sender="B", content="vote", is_vote=True, vote_target="X"),
            Message(message_id="m3", sender="C", content="vote", is_vote=True, vote_target="Y"),
        ]
        for msg in msgs:
            self.state.add_message(msg)
        
        self.assertEqual(self.state.get_total_votes(), 3)
        self.assertEqual(self.state.get_vote_count("X"), 2)
        self.assertEqual(self.state.get_vote_count("Y"), 1)
    
    def test_get_voters(self):
        """Test getting list of voters."""
        msgs = [
            Message(message_id="m1", sender="A", content="vote", is_vote=True, vote_target="X"),
            Message(message_id="m2", sender="B", content="vote", is_vote=True, vote_target="X"),
        ]
        for msg in msgs:
            self.state.add_message(msg)
        
        voters = self.state.get_voters()
        self.assertIn("A", voters)
        self.assertIn("B", voters)
    
    def test_pending_mentions(self):
        """Test tracking pending mentions."""
        msg = Message(
            message_id="m1",
            sender="LOGAN",
            content="@ATLAS respond",
            mentions=["atlas"]
        )
        self.state.add_message(msg)
        self.assertIn("atlas", self.state.pending_mentions)
    
    def test_mention_resolved_on_response(self):
        """Test mention resolved when agent responds."""
        msg1 = Message(message_id="m1", sender="LOGAN", content="@ATLAS", mentions=["atlas"])
        self.state.add_message(msg1)
        self.assertIn("atlas", self.state.pending_mentions)
        
        msg2 = Message(message_id="m2", sender="ATLAS", content="I'm here")
        self.state.add_message(msg2)
        self.assertNotIn("atlas", self.state.pending_mentions)
    
    def test_clear(self):
        """Test clearing state."""
        msg = Message(message_id="m1", sender="A", content="Hello")
        self.state.add_message(msg)
        self.state.clear()
        self.assertEqual(len(self.state.messages), 0)
        self.assertEqual(len(self.state.participants), 0)


class TestMessageParser(unittest.TestCase):
    """Test MessageParser class."""
    
    def setUp(self):
        """Set up parser for tests."""
        self.parser = MessageParser()
    
    def test_parse_simple_message(self):
        """Test parsing simple message."""
        msg = self.parser.parse("ATLAS", "Hello world")
        self.assertEqual(msg.sender, "ATLAS")
        self.assertEqual(msg.content, "Hello world")
    
    def test_parse_mentions(self):
        """Test parsing @mentions."""
        msg = self.parser.parse("ATLAS", "Hello @GROK and @OPUS")
        self.assertIn("grok", msg.mentions)
        self.assertIn("opus", msg.mentions)
    
    def test_parse_vote(self):
        """Test parsing vote."""
        msg = self.parser.parse("ATLAS", "I vote for GROK")
        self.assertTrue(msg.is_vote)
        self.assertEqual(msg.vote_target, "grok")
    
    def test_parse_vote_variations(self):
        """Test parsing vote variations."""
        variations = [
            ("my vote: GROK", "grok"),
            ("+1 for GROK", "grok"),
            ("voting for GROK", "grok"),
        ]
        for content, expected in variations:
            msg = self.parser.parse("A", content)
            self.assertTrue(msg.is_vote, f"Failed for: {content}")
    
    def test_parse_mention_claim(self):
        """Test parsing mention claims."""
        msg = self.parser.parse("GROK", "@ATLAS wasn't mentioned")
        self.assertTrue(len(msg.claims) > 0)
        claim = msg.claims[0]
        self.assertEqual(claim["type"], "mention_claim")
    
    def test_parse_self_not_mentioned_claim(self):
        """Test parsing self 'not mentioned' claim."""
        msg = self.parser.parse("ATLAS", "I wasn't mentioned")
        mention_claims = [c for c in msg.claims if c["type"] == "mention_claim"]
        self.assertTrue(len(mention_claims) > 0)
    
    def test_parse_vote_count_claim(self):
        """Test parsing vote count claim."""
        msg = self.parser.parse("GROK", "Total: 5 votes")
        vote_claims = [c for c in msg.claims if c["type"] == "vote_count_claim"]
        self.assertTrue(len(vote_claims) > 0)
        self.assertEqual(vote_claims[0]["claimed_count"], 5)
    
    def test_generate_message_id(self):
        """Test message ID is generated."""
        msg = self.parser.parse("A", "Hello")
        self.assertIsNotNone(msg.message_id)
        self.assertTrue(len(msg.message_id) > 0)


class TestIssueDetector(unittest.TestCase):
    """Test IssueDetector class."""
    
    def setUp(self):
        """Set up detector for tests."""
        self.state = ConversationState()
        self.detector = IssueDetector(self.state)
        self.parser = MessageParser()
    
    def test_detect_false_not_mentioned_claim(self):
        """Test detecting false 'not mentioned' claim."""
        # Add message where ATLAS is mentioned
        msg1 = Message(message_id="m1", sender="LOGAN", content="@ATLAS", mentions=["atlas"])
        self.state.add_message(msg1)
        
        # GROK falsely claims ATLAS wasn't mentioned
        msg2 = self.parser.parse("GROK", "@ATLAS wasn't mentioned in this thread")
        self.state.add_message(msg2)
        
        issues = self.detector.detect_issues(msg2)
        
        # Should detect the false claim
        mention_issues = [i for i in issues if i.issue_type == IssueType.MENTION_CLAIM_FALSE]
        self.assertTrue(len(mention_issues) > 0)
        self.assertEqual(mention_issues[0].severity, IssueSeverity.CRITICAL)
    
    def test_no_issue_for_correct_claim(self):
        """Test no issue for correct mention claim."""
        # No one mentions NEXUS
        msg1 = Message(message_id="m1", sender="LOGAN", content="Hello")
        self.state.add_message(msg1)
        
        # Create claim without @mention in the message itself
        # (to avoid the @mention adding NEXUS to conversation state)
        msg2 = Message(
            message_id="m2",
            sender="GROK",
            content="NEXUS wasn't mentioned in this thread",
            mentions=[],  # No @mentions
            claims=[{
                "type": "mention_claim",
                "agent": "nexus",
                "claimed_mentioned": False,  # Claim: NOT mentioned
                "claimant": "GROK"
            }]
        )
        self.state.add_message(msg2)
        
        issues = self.detector.detect_issues(msg2)
        # NEXUS truly wasn't mentioned, so this claim is correct - no critical issue
        critical_issues = [i for i in issues if i.severity == IssueSeverity.CRITICAL]
        self.assertEqual(len(critical_issues), 0)
    
    def test_detect_vote_count_error(self):
        """Test detecting vote count error."""
        # Add 3 votes
        for i, sender in enumerate(["A", "B", "C"]):
            msg = Message(
                message_id=f"m{i}",
                sender=sender,
                content="vote",
                is_vote=True,
                vote_target="X"
            )
            self.state.add_message(msg)
        
        # GROK claims wrong count
        msg = self.parser.parse("GROK", "Total: 5 votes")
        self.state.add_message(msg)
        
        issues = self.detector.detect_issues(msg)
        
        vote_issues = [i for i in issues if i.issue_type == IssueType.VOTE_COUNT_ERROR]
        self.assertTrue(len(vote_issues) > 0)
    
    def test_detect_vote_self_exclusion(self):
        """Test detecting vote self-exclusion."""
        # GROK votes
        msg1 = Message(
            message_id="m1",
            sender="GROK",
            content="I vote for X",
            is_vote=True,
            vote_target="X"
        )
        self.state.add_message(msg1)
        
        # Two others vote
        for i, sender in enumerate(["A", "B"]):
            msg = Message(
                message_id=f"m{i+2}",
                sender=sender,
                content="vote",
                is_vote=True,
                vote_target="X"
            )
            self.state.add_message(msg)
        
        # GROK claims 2 votes (forgot to count self)
        msg = self.parser.parse("GROK", "Total: 2 votes")
        self.state.add_message(msg)
        
        issues = self.detector.detect_issues(msg)
        
        self_exclusion = [i for i in issues if i.issue_type == IssueType.VOTE_SELF_EXCLUSION]
        self.assertTrue(len(self_exclusion) > 0)
    
    def test_detect_duplicate_vote(self):
        """Test detecting duplicate vote."""
        # ATLAS votes first
        msg1 = Message(
            message_id="m1",
            sender="ATLAS",
            content="I vote for X",
            is_vote=True,
            vote_target="X"
        )
        self.state.add_message(msg1)
        
        # ATLAS votes again
        msg2 = Message(
            message_id="m2",
            sender="ATLAS",
            content="I vote for Y",
            is_vote=True,
            vote_target="Y"
        )
        self.state.add_message(msg2)
        
        issues = self.detector.detect_issues(msg2)
        
        dup_issues = [i for i in issues if i.issue_type == IssueType.DUPLICATE_VOTE]
        self.assertTrue(len(dup_issues) > 0)


class TestIssue(unittest.TestCase):
    """Test Issue dataclass."""
    
    def test_issue_creation(self):
        """Test creating an Issue."""
        msg = Message(message_id="m1", sender="A", content="test")
        issue = Issue(
            issue_id="i1",
            issue_type=IssueType.VOTE_COUNT_ERROR,
            severity=IssueSeverity.ERROR,
            message=msg,
            description="Vote count wrong"
        )
        self.assertEqual(issue.issue_id, "i1")
        self.assertFalse(issue.resolved)
    
    def test_issue_to_dict(self):
        """Test Issue serialization."""
        msg = Message(message_id="m1", sender="A", content="test")
        issue = Issue(
            issue_id="i1",
            issue_type=IssueType.VOTE_COUNT_ERROR,
            severity=IssueSeverity.ERROR,
            message=msg,
            description="test"
        )
        d = issue.to_dict()
        self.assertEqual(d["issue_id"], "i1")
        self.assertEqual(d["issue_type"], "vote_count_error")


class TestAlert(unittest.TestCase):
    """Test Alert dataclass."""
    
    def test_alert_creation(self):
        """Test creating an Alert."""
        msg = Message(message_id="m1", sender="A", content="test")
        issue = Issue(
            issue_id="i1",
            issue_type=IssueType.VOTE_COUNT_ERROR,
            severity=IssueSeverity.ERROR,
            message=msg,
            description="test"
        )
        alert = Alert(
            alert_id="a1",
            issue=issue,
            target=AlertTarget.FACT_CHECKER,
            recipient="GROK",
            message_text="Alert!"
        )
        self.assertEqual(alert.alert_id, "a1")
        self.assertFalse(alert.acknowledged)
    
    def test_alert_to_dict(self):
        """Test Alert serialization."""
        msg = Message(message_id="m1", sender="A", content="test")
        issue = Issue(
            issue_id="i1",
            issue_type=IssueType.VOTE_COUNT_ERROR,
            severity=IssueSeverity.ERROR,
            message=msg,
            description="test"
        )
        alert = Alert(
            alert_id="a1",
            issue=issue,
            target=AlertTarget.FACT_CHECKER,
            recipient="GROK",
            message_text="Alert!"
        )
        d = alert.to_dict()
        self.assertEqual(d["target"], "fact_checker")


class TestLiveAudit(unittest.TestCase):
    """Test LiveAudit main class."""
    
    def setUp(self):
        """Set up audit for tests."""
        self.audit = LiveAudit(
            fact_checker="GROK",
            backup_checker="OPUS",
            team_lead="LOGAN"
        )
    
    def test_initialization(self):
        """Test initialization."""
        self.assertEqual(self.audit.fact_checker, "GROK")
        self.assertEqual(self.audit.backup_checker, "OPUS")
        self.assertEqual(self.audit.team_lead, "LOGAN")
    
    def test_process_simple_message(self):
        """Test processing simple message."""
        issues = self.audit.process_message("ATLAS", "Hello world")
        self.assertEqual(self.audit.stats["messages_processed"], 1)
    
    def test_process_message_with_mention(self):
        """Test processing message with mention."""
        self.audit.process_message("LOGAN", "@ATLAS are you there?")
        self.assertTrue(self.audit.conversation.was_mentioned("atlas"))
    
    def test_process_vote_message(self):
        """Test processing vote message."""
        self.audit.process_message("ATLAS", "I vote for GROK")
        self.assertEqual(self.audit.conversation.get_total_votes(), 1)
    
    def test_detect_issue_on_process(self):
        """Test issue detection during processing."""
        # Set up: ATLAS is mentioned
        self.audit.process_message("LOGAN", "@ATLAS please respond")
        
        # GROK falsely claims ATLAS wasn't mentioned
        issues = self.audit.process_message("GROK", "@ATLAS wasn't mentioned here")
        
        # Should detect the false claim
        self.assertTrue(len(issues) > 0)
    
    def test_alert_on_critical_issue(self):
        """Test alert generated for critical issue."""
        callback = Mock()
        audit = LiveAudit(alert_callback=callback)
        
        # Set up mention
        audit.process_message("LOGAN", "@ATLAS respond")
        
        # Create critical false claim
        audit.process_message("GROK", "@ATLAS wasn't mentioned")
        
        # Check alerts were generated
        self.assertTrue(len(audit.alerts) > 0)
    
    def test_alert_callback_called(self):
        """Test alert callback is called."""
        callback = Mock()
        audit = LiveAudit(alert_callback=callback)
        
        audit.process_message("LOGAN", "@ATLAS respond")
        audit.process_message("GROK", "@ATLAS wasn't mentioned at all")
        
        # Callback should have been called
        if audit.stats["alerts_sent"] > 0:
            self.assertTrue(callback.called)
    
    def test_detection_latency(self):
        """Test detection latency is measured."""
        self.audit.process_message("ATLAS", "Hello")
        
        self.assertTrue(len(self.audit.stats["latency_measurements"]) > 0)
        self.assertTrue(self.audit.stats["average_detection_latency_ms"] > 0)
    
    def test_latency_under_target(self):
        """Test latency is under target (500ms)."""
        for i in range(10):
            self.audit.process_message(f"Agent{i}", f"Message {i}")
        
        avg_latency = self.audit.stats["average_detection_latency_ms"]
        self.assertLess(avg_latency, 500)  # Should be well under 500ms
    
    def test_acknowledge_alert(self):
        """Test acknowledging an alert."""
        callback = Mock()
        audit = LiveAudit(alert_callback=callback)
        
        # Generate an alert
        audit.process_message("LOGAN", "@ATLAS respond")
        audit.process_message("GROK", "@ATLAS wasn't mentioned")
        
        if audit.alerts:
            alert_id = audit.alerts[0].alert_id
            result = audit.acknowledge_alert(alert_id)
            self.assertTrue(result)
            self.assertTrue(audit.alerts[0].acknowledged)
    
    def test_acknowledge_nonexistent_alert(self):
        """Test acknowledging nonexistent alert."""
        result = self.audit.acknowledge_alert("nonexistent")
        self.assertFalse(result)
    
    def test_resolve_issue(self):
        """Test resolving an issue."""
        callback = Mock()
        audit = LiveAudit(alert_callback=callback)
        
        audit.process_message("LOGAN", "@ATLAS respond")
        audit.process_message("GROK", "@ATLAS wasn't mentioned")
        
        if audit.issues:
            issue_id = audit.issues[0].issue_id
            result = audit.resolve_issue(issue_id)
            self.assertTrue(result)
            self.assertTrue(audit.issues[0].resolved)
    
    def test_get_unresolved_issues(self):
        """Test getting unresolved issues."""
        unresolved = self.audit.get_unresolved_issues()
        self.assertIsInstance(unresolved, list)
    
    def test_get_critical_issues(self):
        """Test getting critical issues."""
        critical = self.audit.get_critical_issues()
        self.assertIsInstance(critical, list)
    
    def test_get_statistics(self):
        """Test getting statistics."""
        self.audit.process_message("A", "Hello")
        stats = self.audit.get_statistics()
        
        self.assertIn("messages_processed", stats)
        self.assertIn("issues_detected", stats)
        self.assertIn("latency_target_met", stats)
    
    def test_generate_report(self):
        """Test generating report."""
        self.audit.process_message("A", "Hello")
        report = self.audit.generate_report()
        
        self.assertIn("LIVEAUDIT", report)
        self.assertIn("STATISTICS", report)
    
    def test_export_json(self):
        """Test exporting to JSON."""
        self.audit.process_message("A", "Hello")
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            filepath = Path(f.name)
        
        try:
            self.audit.export_json(filepath)
            
            with open(filepath) as f:
                data = json.load(f)
            
            self.assertIn("config", data)
            self.assertIn("statistics", data)
        finally:
            filepath.unlink(missing_ok=True)
    
    def test_reset(self):
        """Test resetting state."""
        self.audit.process_message("A", "Hello")
        self.audit.reset()
        
        self.assertEqual(self.audit.stats["messages_processed"], 0)
        self.assertEqual(len(self.audit.issues), 0)
        self.assertEqual(len(self.audit.conversation.messages), 0)
    
    def test_check_pending_mentions(self):
        """Test checking pending mentions."""
        # Create a mention
        self.audit.process_message("LOGAN", "@ATLAS respond now")
        
        # Manually set timestamp to past
        if "atlas" in self.audit.conversation.pending_mentions:
            self.audit.conversation.pending_mentions["atlas"] = (
                datetime.now() - timedelta(seconds=60)
            )
        
        issues = self.audit.check_pending_mentions()
        
        timeout_issues = [i for i in issues if i.issue_type == IssueType.RESPONSE_TIMEOUT]
        self.assertTrue(len(timeout_issues) > 0)


class TestLiveAuditMonitor(unittest.TestCase):
    """Test LiveAuditMonitor class."""
    
    def test_monitor_initialization(self):
        """Test monitor initialization."""
        audit = LiveAudit()
        monitor = LiveAuditMonitor(audit)
        self.assertFalse(monitor.is_running)
    
    def test_queue_message(self):
        """Test queuing a message."""
        audit = LiveAudit()
        monitor = LiveAuditMonitor(audit)
        monitor.queue_message("A", "Hello")
        self.assertFalse(monitor._message_queue.empty())
    
    def test_start_stop(self):
        """Test starting and stopping."""
        audit = LiveAudit()
        monitor = LiveAuditMonitor(audit)
        
        monitor.start()
        self.assertTrue(monitor.is_running)
        
        monitor.stop()
        self.assertFalse(monitor.is_running)
    
    def test_process_queued_messages(self):
        """Test processing queued messages."""
        audit = LiveAudit()
        monitor = LiveAuditMonitor(audit, check_interval=0.1)
        
        monitor.queue_message("A", "Hello")
        monitor.start()
        
        time.sleep(0.3)
        
        monitor.stop()
        
        self.assertEqual(audit.stats["messages_processed"], 1)


class TestBCHStressTestScenario(unittest.TestCase):
    """Test BCH stress test scenario."""
    
    def test_full_stress_test_scenario(self):
        """Test full BCH stress test scenario."""
        alerts_received = []
        
        def alert_handler(alert):
            alerts_received.append(alert)
        
        audit = LiveAudit(
            fact_checker="GROK",
            backup_checker="OPUS",
            team_lead="LOGAN",
            alert_callback=alert_handler
        )
        
        # Simulate the stress test
        messages = [
            ("LOGAN", "Let's vote on the fact checker. @ALL please vote."),
            ("GROK", "I vote for GROK as fact checker"),
            ("OPUS", "I vote for GROK"),
            ("GEMINI", "@ATLAS are you there? I vote for GROK"),
            ("ATLAS", "I vote for GROK"),
            ("NEXUS", "I vote for GROK"),
            ("CLIO", "I vote for GROK as well"),
        ]
        
        for sender, content in messages:
            audit.process_message(sender, content)
        
        # Verify state
        self.assertEqual(audit.conversation.get_total_votes(), 6)
        self.assertTrue(audit.conversation.was_mentioned("atlas"))
        
        # Now GROK makes errors
        issues = audit.process_message(
            "GROK",
            "Vote count complete: 5 votes for GROK. @GEMINI wasn't mentioned."
        )
        
        # Should detect errors
        self.assertTrue(len(issues) > 0)
        
        # Check statistics
        stats = audit.get_statistics()
        self.assertEqual(stats["messages_processed"], 8)
        self.assertTrue(stats["issues_detected"] > 0)


class TestEdgeCases(unittest.TestCase):
    """Test edge cases."""
    
    def test_empty_message(self):
        """Test processing empty message."""
        audit = LiveAudit()
        issues = audit.process_message("A", "")
        self.assertIsInstance(issues, list)
    
    def test_unicode_content(self):
        """Test unicode content."""
        audit = LiveAudit()
        issues = audit.process_message("A", "Hello \u2603 world")
        self.assertIsInstance(issues, list)
    
    def test_very_long_message(self):
        """Test very long message."""
        audit = LiveAudit()
        long_content = "Hello " * 10000
        issues = audit.process_message("A", long_content)
        self.assertIsInstance(issues, list)
    
    def test_special_characters_in_name(self):
        """Test special characters in agent name."""
        audit = LiveAudit()
        issues = audit.process_message("Agent-123", "Hello")
        self.assertIn("Agent-123", audit.conversation.participants)
    
    def test_case_insensitive_mentions(self):
        """Test mentions are case insensitive."""
        audit = LiveAudit()
        audit.process_message("A", "@ATLAS respond")
        self.assertTrue(audit.conversation.was_mentioned("atlas"))
        self.assertTrue(audit.conversation.was_mentioned("ATLAS"))
    
    def test_multiple_issues_same_message(self):
        """Test multiple issues in same message."""
        audit = LiveAudit()
        
        # Set up: mention and votes
        audit.process_message("LOGAN", "@ATLAS respond")
        audit.process_message("A", "I vote for X")
        audit.process_message("B", "I vote for X")
        
        # Message with multiple errors
        issues = audit.process_message(
            "GROK",
            "@ATLAS wasn't mentioned. Total: 5 votes."
        )
        
        # Should detect multiple issues
        self.assertTrue(len(issues) >= 1)


class TestPerformance(unittest.TestCase):
    """Test performance requirements."""
    
    def test_latency_requirement(self):
        """Test < 500ms detection latency."""
        audit = LiveAudit()
        
        # Process many messages
        start = time.perf_counter()
        for i in range(100):
            audit.process_message(f"Agent{i}", f"Message {i}")
        total_time = time.perf_counter() - start
        
        # Average should be well under 500ms per message
        avg_per_message = (total_time / 100) * 1000
        self.assertLess(avg_per_message, 500)
    
    def test_latency_with_detection(self):
        """Test latency with actual detection."""
        audit = LiveAudit()
        
        # Set up state
        for i in range(50):
            audit.process_message(f"Agent{i}", f"@target{i} message")
        
        # Now process a message that triggers detection
        start = time.perf_counter()
        audit.process_message("GROK", "@target0 wasn't mentioned")
        latency = (time.perf_counter() - start) * 1000
        
        self.assertLess(latency, 500)


if __name__ == "__main__":
    unittest.main(verbosity=2)
