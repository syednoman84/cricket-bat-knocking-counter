"""Unit tests for CountManager component."""

import pytest
from datetime import timedelta
import time

from src.count_manager import CountManager
from src.models import SessionStatus


class TestCountManagerBasics:
    """Test basic CountManager functionality."""
    
    def test_initial_state(self):
        """Test that CountManager initializes with correct default state."""
        manager = CountManager()
        
        assert manager.get_current_count() == 0
        state = manager.get_session_state()
        assert state.status == SessionStatus.IDLE
        assert state.count == 0
        assert state.start_time is None
        assert state.total_duration == timedelta(0)
    
    def test_increment_count(self):
        """Test that increment_count increases count by exactly one."""
        manager = CountManager()
        manager.start_session()
        
        new_count = manager.increment_count()
        assert new_count == 1
        assert manager.get_current_count() == 1
        
        new_count = manager.increment_count()
        assert new_count == 2
        assert manager.get_current_count() == 2
    
    def test_increment_count_not_running(self):
        """Test that increment_count raises error when not running."""
        manager = CountManager()
        
        # Cannot increment in IDLE state
        with pytest.raises(RuntimeError, match="not running"):
            manager.increment_count()
        
        # Cannot increment in PAUSED state
        manager.start_session()
        manager.stop_session()
        with pytest.raises(RuntimeError, match="not running"):
            manager.increment_count()
    
    def test_reset_count(self):
        """Test that reset_count sets count to zero and returns to Idle."""
        manager = CountManager()
        manager.start_session()
        manager.increment_count()
        manager.increment_count()
        manager.increment_count()
        
        assert manager.get_current_count() == 3
        
        manager.reset_count()
        
        assert manager.get_current_count() == 0
        state = manager.get_session_state()
        assert state.status == SessionStatus.IDLE
        assert state.start_time is None
        assert state.total_duration == timedelta(0)
    
    def test_reset_from_paused(self):
        """Test that reset works from paused state."""
        manager = CountManager()
        manager.start_session()
        manager.increment_count()
        manager.stop_session()
        
        manager.reset_count()
        
        assert manager.get_current_count() == 0
        assert manager.get_session_state().status == SessionStatus.IDLE


class TestSessionStateTransitions:
    """Test session state machine transitions."""
    
    def test_start_session(self):
        """Test starting a session from Idle state."""
        manager = CountManager()
        
        manager.start_session()
        
        state = manager.get_session_state()
        assert state.status == SessionStatus.RUNNING
        assert state.start_time is not None
    
    def test_start_session_invalid_state(self):
        """Test that start_session fails from non-Idle states."""
        manager = CountManager()
        manager.start_session()
        
        # Cannot start from RUNNING
        with pytest.raises(RuntimeError, match="Cannot start session"):
            manager.start_session()
        
        manager.stop_session()
        
        # Cannot start from PAUSED
        with pytest.raises(RuntimeError, match="Cannot start session"):
            manager.start_session()
    
    def test_stop_session(self):
        """Test stopping a running session."""
        manager = CountManager()
        manager.start_session()
        manager.increment_count()
        
        count_before = manager.get_current_count()
        manager.stop_session()
        
        state = manager.get_session_state()
        assert state.status == SessionStatus.PAUSED
        assert state.count == count_before
        assert manager.get_current_count() == count_before
    
    def test_stop_session_invalid_state(self):
        """Test that stop_session fails from non-Running states."""
        manager = CountManager()
        
        # Cannot stop from IDLE
        with pytest.raises(RuntimeError, match="Cannot stop session"):
            manager.stop_session()
        
        manager.start_session()
        manager.stop_session()
        
        # Cannot stop from PAUSED
        with pytest.raises(RuntimeError, match="Cannot stop session"):
            manager.stop_session()
    
    def test_resume_session(self):
        """Test resuming a paused session."""
        manager = CountManager()
        manager.start_session()
        manager.increment_count()
        manager.stop_session()
        
        count_before = manager.get_current_count()
        manager.resume_session()
        
        state = manager.get_session_state()
        assert state.status == SessionStatus.RUNNING
        assert manager.get_current_count() == count_before
        
        # Should be able to increment after resume
        manager.increment_count()
        assert manager.get_current_count() == count_before + 1
    
    def test_resume_session_invalid_state(self):
        """Test that resume_session fails from non-Paused states."""
        manager = CountManager()
        
        # Cannot resume from IDLE
        with pytest.raises(RuntimeError, match="Cannot resume session"):
            manager.resume_session()
        
        manager.start_session()
        
        # Cannot resume from RUNNING
        with pytest.raises(RuntimeError, match="Cannot resume session"):
            manager.resume_session()
    
    def test_full_state_cycle(self):
        """Test complete state cycle: Idle -> Running -> Paused -> Running -> Idle."""
        manager = CountManager()
        
        # Start: Idle -> Running
        assert manager.get_session_state().status == SessionStatus.IDLE
        manager.start_session()
        assert manager.get_session_state().status == SessionStatus.RUNNING
        
        # Stop: Running -> Paused
        manager.increment_count()
        manager.stop_session()
        assert manager.get_session_state().status == SessionStatus.PAUSED
        assert manager.get_current_count() == 1
        
        # Resume: Paused -> Running
        manager.resume_session()
        assert manager.get_session_state().status == SessionStatus.RUNNING
        manager.increment_count()
        assert manager.get_current_count() == 2
        
        # Reset: Running -> Idle
        manager.reset_count()
        assert manager.get_session_state().status == SessionStatus.IDLE
        assert manager.get_current_count() == 0


class TestSessionDuration:
    """Test session duration calculation."""
    
    def test_idle_duration_is_zero(self):
        """Test that duration is zero in Idle state."""
        manager = CountManager()
        
        duration = manager.get_session_duration()
        assert duration == timedelta(0)
    
    def test_running_duration_increases(self):
        """Test that duration increases while running."""
        manager = CountManager()
        manager.start_session()
        
        time.sleep(0.05)  # Sleep 50ms
        
        duration = manager.get_session_duration()
        assert duration.total_seconds() > 0
        assert duration.total_seconds() >= 0.04  # Allow some tolerance
    
    def test_paused_duration_preserved(self):
        """Test that duration is preserved when paused."""
        manager = CountManager()
        manager.start_session()
        
        time.sleep(0.05)  # Sleep 50ms
        
        manager.stop_session()
        duration_at_pause = manager.get_session_duration()
        
        time.sleep(0.05)  # Sleep another 50ms while paused
        
        duration_after_wait = manager.get_session_duration()
        
        # Duration should not increase significantly while paused
        # Allow small tolerance for timing precision
        assert abs((duration_after_wait - duration_at_pause).total_seconds()) < 0.01
    
    def test_resume_continues_duration(self):
        """Test that duration continues accumulating after resume."""
        manager = CountManager()
        manager.start_session()
        
        time.sleep(0.05)  # Sleep 50ms
        
        manager.stop_session()
        duration_at_pause = manager.get_session_duration()
        
        manager.resume_session()
        time.sleep(0.05)  # Sleep another 50ms
        
        duration_after_resume = manager.get_session_duration()
        
        # Total duration should be approximately 100ms
        assert duration_after_resume > duration_at_pause
        assert duration_after_resume.total_seconds() >= 0.08  # Allow tolerance
    
    def test_reset_clears_duration(self):
        """Test that reset clears the duration."""
        manager = CountManager()
        manager.start_session()
        
        time.sleep(0.05)
        
        manager.reset_count()
        
        duration = manager.get_session_duration()
        assert duration == timedelta(0)


class TestCountAccuracy:
    """Test count accuracy across various scenarios."""
    
    def test_multiple_increments(self):
        """Test multiple increments maintain accuracy."""
        manager = CountManager()
        manager.start_session()
        
        for i in range(1, 101):
            count = manager.increment_count()
            assert count == i
            assert manager.get_current_count() == i
    
    def test_count_preserved_across_pause_resume(self):
        """Test that count is preserved through stop/resume cycles."""
        manager = CountManager()
        manager.start_session()
        
        # Increment to 5
        for _ in range(5):
            manager.increment_count()
        
        assert manager.get_current_count() == 5
        
        # Stop and resume
        manager.stop_session()
        assert manager.get_current_count() == 5
        
        manager.resume_session()
        assert manager.get_current_count() == 5
        
        # Continue incrementing
        for _ in range(3):
            manager.increment_count()
        
        assert manager.get_current_count() == 8
    
    def test_large_count_values(self):
        """Test that manager handles large count values."""
        manager = CountManager()
        manager.start_session()
        
        # Increment to 10000
        for _ in range(10000):
            manager.increment_count()
        
        assert manager.get_current_count() == 10000
        
        state = manager.get_session_state()
        assert state.count == 10000


class TestGetSessionState:
    """Test get_session_state method."""
    
    def test_session_state_reflects_current_state(self):
        """Test that session state accurately reflects current state."""
        manager = CountManager()
        
        # Idle state
        state = manager.get_session_state()
        assert state.status == SessionStatus.IDLE
        assert state.count == 0
        
        # Running state
        manager.start_session()
        manager.increment_count()
        state = manager.get_session_state()
        assert state.status == SessionStatus.RUNNING
        assert state.count == 1
        assert state.start_time is not None
        
        # Paused state
        manager.stop_session()
        state = manager.get_session_state()
        assert state.status == SessionStatus.PAUSED
        assert state.count == 1
    
    def test_session_state_immutable(self):
        """Test that returned SessionState is immutable."""
        manager = CountManager()
        manager.start_session()
        
        state = manager.get_session_state()
        
        # SessionState is frozen dataclass, should not allow modification
        with pytest.raises(Exception):  # FrozenInstanceError
            state.count = 999
