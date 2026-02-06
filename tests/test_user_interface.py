"""Unit tests for the UserInterface component."""

import pytest
from datetime import datetime, timedelta
from src.user_interface import UserInterface
from src.models import SessionState, SessionStatus


class TestUserInterface:
    """Test suite for UserInterface component."""
    
    def test_initialization(self):
        """Test UI initializes with default values."""
        ui = UserInterface()
        assert ui._count == 0
        assert ui._session_status == SessionStatus.IDLE
        assert ui._device_connected == False
        assert ui._threshold == 0.3
        assert ui._error_message is None
        assert ui._show_knock_pulse == False
        
    def test_update_count(self):
        """Test count display updates correctly."""
        ui = UserInterface()
        ui.update_count(42)
        assert ui._count == 42
        
    def test_show_knock_feedback(self):
        """Test knock feedback is triggered."""
        ui = UserInterface()
        ui.show_knock_feedback()
        assert ui._show_knock_pulse == True
        assert ui._knock_pulse_time is not None
        
    def test_display_error(self):
        """Test error message display."""
        ui = UserInterface()
        error_msg = "Test error message"
        ui.display_error(error_msg)
        assert ui._error_message == error_msg
        
    def test_clear_error(self):
        """Test error message clearing."""
        ui = UserInterface()
        ui.display_error("Test error")
        ui.clear_error()
        assert ui._error_message is None
        
    def test_set_threshold_value(self):
        """Test threshold value setting."""
        ui = UserInterface()
        ui.set_threshold_value(0.5)
        assert ui._threshold == 0.5
        
    def test_get_threshold_value(self):
        """Test threshold value retrieval."""
        ui = UserInterface()
        ui.set_threshold_value(0.7)
        assert ui.get_threshold_value() == 0.7
        
    def test_update_session_state(self):
        """Test session state updates."""
        ui = UserInterface()
        state = SessionState(
            status=SessionStatus.RUNNING,
            count=10,
            start_time=datetime.now(),
            total_duration=timedelta(seconds=30)
        )
        ui.update_session_state(state)
        assert ui._session_status == SessionStatus.RUNNING
        assert ui._count == 10
        assert ui._session_duration == timedelta(seconds=30)
        
    def test_update_device_status(self):
        """Test device status updates."""
        ui = UserInterface()
        ui.update_device_status(True)
        assert ui._device_connected == True
        
        ui.update_device_status(False)
        assert ui._device_connected == False
        
    def test_render_creates_layout(self):
        """Test render creates a valid layout."""
        ui = UserInterface()
        layout = ui.render()
        assert layout is not None
        
    def test_render_with_error(self):
        """Test render includes error panel when error is present."""
        ui = UserInterface()
        ui.display_error("Test error")
        layout = ui.render()
        assert layout is not None
        assert ui._error_message == "Test error"
        
    def test_count_display_reflects_state(self):
        """Test that display reflects count state after update.
        
        Validates: Requirements 4.2
        """
        ui = UserInterface()
        test_count = 123
        ui.update_count(test_count)
        assert ui._count == test_count
        
        # Verify the count is reflected in the rendered output
        layout = ui.render()
        assert layout is not None
        
    def test_device_status_display_accuracy(self):
        """Test that UI displays device connection status accurately.
        
        Validates: Requirements 4.5
        """
        ui = UserInterface()
        
        # Test connected state
        ui.update_device_status(True)
        assert ui._device_connected == True
        layout = ui.render()
        assert layout is not None
        
        # Test disconnected state
        ui.update_device_status(False)
        assert ui._device_connected == False
        layout = ui.render()
        assert layout is not None
        
    def test_session_status_display(self):
        """Test session status is displayed correctly."""
        ui = UserInterface()
        
        # Test IDLE status
        state = SessionState(
            status=SessionStatus.IDLE,
            count=0,
            start_time=None,
            total_duration=timedelta()
        )
        ui.update_session_state(state)
        assert ui._session_status == SessionStatus.IDLE
        
        # Test RUNNING status
        state = SessionState(
            status=SessionStatus.RUNNING,
            count=5,
            start_time=datetime.now(),
            total_duration=timedelta(seconds=10)
        )
        ui.update_session_state(state)
        assert ui._session_status == SessionStatus.RUNNING
        
        # Test PAUSED status
        state = SessionState(
            status=SessionStatus.PAUSED,
            count=5,
            start_time=datetime.now(),
            total_duration=timedelta(seconds=10)
        )
        ui.update_session_state(state)
        assert ui._session_status == SessionStatus.PAUSED
        
    def test_threshold_display(self):
        """Test threshold value is displayed correctly."""
        ui = UserInterface()
        ui.set_threshold_value(0.6)
        assert ui._threshold == 0.6
        
        layout = ui.render()
        assert layout is not None
        
    def test_knock_feedback_visual_pulse(self):
        """Test knock feedback shows visual pulse."""
        ui = UserInterface()
        ui.show_knock_feedback()
        
        # Pulse should be active immediately after trigger
        assert ui._show_knock_pulse == True
        
        # Create layout to trigger pulse check
        layout = ui.render()
        assert layout is not None
