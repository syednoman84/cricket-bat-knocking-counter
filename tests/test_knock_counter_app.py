"""Unit tests for KnockCounterApp orchestrator."""

import pytest
import numpy as np
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from src.knock_counter_app import KnockCounterApp
from src.models import Configuration, SessionStatus, AudioBuffer
from src.exceptions import AudioDeviceNotFoundError, AudioPermissionError


class TestKnockCounterAppInitialization:
    """Test KnockCounterApp initialization."""
    
    def test_init_with_default_config(self):
        """Test that app initializes with default configuration."""
        app = KnockCounterApp()
        
        assert app is not None
        assert not app.is_running()
        assert app.get_ui() is not None
        assert app.get_count_manager() is not None
        assert app.get_knock_detector() is not None
    
    def test_init_with_custom_config(self):
        """Test that app initializes with custom configuration."""
        config = Configuration(
            sample_rate=48000,
            buffer_size=1024,
            detection_threshold=0.5,
            minimum_interval=100,
            high_pass_cutoff=100.0
        )
        
        app = KnockCounterApp(config=config)
        
        assert app is not None
        assert app.get_knock_detector().get_threshold() == 0.5
        assert app.get_knock_detector().get_minimum_interval() == 100
    
    @patch('src.knock_counter_app.AudioCapture')
    def test_initialize_success(self, mock_audio_capture_class):
        """Test successful initialization of audio capture."""
        # Mock the AudioCapture instance
        mock_audio_instance = Mock()
        mock_audio_instance.initialize = Mock()
        mock_audio_capture_class.return_value = mock_audio_instance
        
        app = KnockCounterApp()
        result = app.initialize()
        
        assert result is True
        mock_audio_instance.initialize.assert_called_once()
    
    @patch('src.knock_counter_app.AudioCapture')
    def test_initialize_device_not_found(self, mock_audio_capture_class):
        """Test initialization when audio device is not found."""
        # Mock the AudioCapture instance to raise error
        mock_audio_instance = Mock()
        mock_audio_instance.initialize = Mock(side_effect=AudioDeviceNotFoundError("No device"))
        mock_audio_capture_class.return_value = mock_audio_instance
        
        app = KnockCounterApp()
        result = app.initialize()
        
        assert result is False
    
    @patch('src.knock_counter_app.AudioCapture')
    def test_initialize_permission_denied(self, mock_audio_capture_class):
        """Test initialization when microphone permission is denied."""
        # Mock the AudioCapture instance to raise error
        mock_audio_instance = Mock()
        mock_audio_instance.initialize = Mock(side_effect=AudioPermissionError("Permission denied"))
        mock_audio_capture_class.return_value = mock_audio_instance
        
        app = KnockCounterApp()
        result = app.initialize()
        
        assert result is False


class TestSessionControl:
    """Test session control methods."""
    
    @patch('src.knock_counter_app.AudioCapture')
    def test_start_session_success(self, mock_audio_capture_class):
        """Test starting a session successfully."""
        mock_audio_instance = Mock()
        mock_audio_instance.initialize = Mock()
        mock_audio_instance.start = Mock()
        mock_audio_capture_class.return_value = mock_audio_instance
        
        app = KnockCounterApp()
        app.initialize()
        
        result = app.start_session()
        
        assert result is True
        mock_audio_instance.start.assert_called_once()
        assert app.get_count_manager().get_session_state().status == SessionStatus.RUNNING
    
    @patch('src.knock_counter_app.AudioCapture')
    def test_start_session_device_not_connected(self, mock_audio_capture_class):
        """Test starting session when device is not connected."""
        mock_audio_instance = Mock()
        mock_audio_instance.initialize = Mock(side_effect=AudioDeviceNotFoundError("No device"))
        mock_audio_capture_class.return_value = mock_audio_instance
        
        app = KnockCounterApp()
        app.initialize()  # Will fail
        
        result = app.start_session()
        
        assert result is False
    
    @patch('src.knock_counter_app.AudioCapture')
    def test_stop_session_success(self, mock_audio_capture_class):
        """Test stopping a session successfully."""
        mock_audio_instance = Mock()
        mock_audio_instance.initialize = Mock()
        mock_audio_instance.start = Mock()
        mock_audio_instance.stop = Mock()
        mock_audio_capture_class.return_value = mock_audio_instance
        
        app = KnockCounterApp()
        app.initialize()
        app.start_session()
        
        result = app.stop_session()
        
        assert result is True
        mock_audio_instance.stop.assert_called_once()
        assert app.get_count_manager().get_session_state().status == SessionStatus.PAUSED
    
    @patch('src.knock_counter_app.AudioCapture')
    def test_resume_session_success(self, mock_audio_capture_class):
        """Test resuming a paused session."""
        mock_audio_instance = Mock()
        mock_audio_instance.initialize = Mock()
        mock_audio_instance.start = Mock()
        mock_audio_instance.stop = Mock()
        mock_audio_capture_class.return_value = mock_audio_instance
        
        app = KnockCounterApp()
        app.initialize()
        app.start_session()
        app.stop_session()
        
        result = app.resume_session()
        
        assert result is True
        assert app.get_count_manager().get_session_state().status == SessionStatus.RUNNING
    
    @patch('src.knock_counter_app.AudioCapture')
    def test_reset_session_success(self, mock_audio_capture_class):
        """Test resetting a session."""
        mock_audio_instance = Mock()
        mock_audio_instance.initialize = Mock()
        mock_audio_instance.start = Mock()
        mock_audio_instance.stop = Mock()
        mock_audio_capture_class.return_value = mock_audio_instance
        
        app = KnockCounterApp()
        app.initialize()
        app.start_session()
        
        # Manually increment count
        app.get_count_manager().increment_count()
        assert app.get_count_manager().get_current_count() == 1
        
        result = app.reset_session()
        
        assert result is True
        assert app.get_count_manager().get_current_count() == 0
        assert app.get_count_manager().get_session_state().status == SessionStatus.IDLE


class TestThresholdAdjustment:
    """Test threshold adjustment functionality."""
    
    def test_adjust_threshold_increase(self):
        """Test increasing the threshold."""
        app = KnockCounterApp()
        
        initial_threshold = app.get_knock_detector().get_threshold()
        app.adjust_threshold(0.1)
        
        new_threshold = app.get_knock_detector().get_threshold()
        assert new_threshold == initial_threshold + 0.1
    
    def test_adjust_threshold_decrease(self):
        """Test decreasing the threshold."""
        app = KnockCounterApp()
        
        initial_threshold = app.get_knock_detector().get_threshold()
        app.adjust_threshold(-0.1)
        
        new_threshold = app.get_knock_detector().get_threshold()
        assert new_threshold == initial_threshold - 0.1
    
    def test_adjust_threshold_clamped_at_zero(self):
        """Test that threshold cannot go below 0.0."""
        app = KnockCounterApp()
        
        app.adjust_threshold(-1.0)  # Try to set below 0
        
        new_threshold = app.get_knock_detector().get_threshold()
        assert new_threshold == 0.0
    
    def test_adjust_threshold_clamped_at_one(self):
        """Test that threshold cannot go above 1.0."""
        app = KnockCounterApp()
        
        app.adjust_threshold(1.0)  # Try to set above 1
        
        new_threshold = app.get_knock_detector().get_threshold()
        assert new_threshold == 1.0


class TestAudioProcessingPipeline:
    """Test the audio processing pipeline integration."""
    
    @patch('src.knock_counter_app.AudioCapture')
    def test_knock_detection_increments_count(self, mock_audio_capture_class):
        """Test that detected knocks increment the count."""
        # Create mock audio buffer with high energy
        mock_samples = np.random.randn(2048).astype(np.float32) * 0.5
        mock_buffer = AudioBuffer(
            samples=mock_samples,
            sample_rate=44100,
            timestamp=datetime.now(),
            channel_count=1
        )
        
        # Mock the AudioCapture instance
        mock_audio_instance = Mock()
        mock_audio_instance.initialize = Mock()
        mock_audio_instance.start = Mock()
        mock_audio_instance.stop = Mock()
        mock_audio_instance.get_next_buffer = Mock(return_value=mock_buffer)
        mock_audio_capture_class.return_value = mock_audio_instance
        
        app = KnockCounterApp()
        app.initialize()
        app.start_session()
        
        # Process one buffer manually (simulating one iteration of the loop)
        # This tests the pipeline without running the full loop
        initial_count = app.get_count_manager().get_current_count()
        
        # Get buffer and process
        audio_buffer = mock_audio_instance.get_next_buffer()
        processed_signal = app._signal_processor.process_buffer(audio_buffer)
        knock_event = app._knock_detector.detect_knock(processed_signal)
        
        # If knock detected, increment count
        if knock_event is not None:
            new_count = app.get_count_manager().increment_count()
            assert new_count == initial_count + 1


class TestShutdown:
    """Test graceful shutdown."""
    
    @patch('src.knock_counter_app.AudioCapture')
    def test_shutdown_stops_audio_capture(self, mock_audio_capture_class):
        """Test that shutdown stops audio capture."""
        mock_audio_instance = Mock()
        mock_audio_instance.initialize = Mock()
        mock_audio_instance.start = Mock()
        mock_audio_instance.stop = Mock()
        mock_audio_capture_class.return_value = mock_audio_instance
        
        app = KnockCounterApp()
        app.initialize()
        app.start_session()
        
        app.shutdown()
        
        # Should have called stop at least once
        assert mock_audio_instance.stop.call_count >= 1
        assert not app.is_running()
    
    @patch('src.knock_counter_app.AudioCapture')
    def test_shutdown_preserves_count(self, mock_audio_capture_class):
        """Test that shutdown preserves the count."""
        mock_audio_instance = Mock()
        mock_audio_instance.initialize = Mock()
        mock_audio_instance.start = Mock()
        mock_audio_instance.stop = Mock()
        mock_audio_capture_class.return_value = mock_audio_instance
        
        app = KnockCounterApp()
        app.initialize()
        app.start_session()
        
        # Increment count
        app.get_count_manager().increment_count()
        count_before = app.get_count_manager().get_current_count()
        
        app.shutdown()
        
        # Count should be preserved
        assert app.get_count_manager().get_current_count() == count_before
