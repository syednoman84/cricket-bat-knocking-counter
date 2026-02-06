"""Unit tests for data models."""

import pytest
import numpy as np
from datetime import datetime, timedelta
from src.models import (
    AudioBuffer,
    Peak,
    ProcessedSignal,
    KnockEvent,
    SessionState,
    SessionStatus,
    Configuration,
)


class TestAudioBuffer:
    """Tests for AudioBuffer data model."""
    
    def test_create_valid_audio_buffer(self):
        """Test creating a valid audio buffer."""
        samples = np.array([0.1, 0.2, 0.3, 0.4])
        timestamp = datetime.now()
        buffer = AudioBuffer(
            samples=samples,
            sample_rate=44100,
            timestamp=timestamp,
            channel_count=1
        )
        
        assert np.array_equal(buffer.samples, samples)
        assert buffer.sample_rate == 44100
        assert buffer.timestamp == timestamp
        assert buffer.channel_count == 1
    
    def test_audio_buffer_invalid_sample_rate(self):
        """Test that negative sample rate raises error."""
        with pytest.raises(ValueError, match="sample_rate must be positive"):
            AudioBuffer(
                samples=np.array([0.1, 0.2]),
                sample_rate=-1,
                timestamp=datetime.now(),
                channel_count=1
            )
    
    def test_audio_buffer_invalid_channel_count(self):
        """Test that invalid channel count raises error."""
        with pytest.raises(ValueError, match="channel_count must be positive"):
            AudioBuffer(
                samples=np.array([0.1, 0.2]),
                sample_rate=44100,
                timestamp=datetime.now(),
                channel_count=0
            )


class TestPeak:
    """Tests for Peak data model."""
    
    def test_create_valid_peak(self):
        """Test creating a valid peak."""
        timestamp = datetime.now()
        peak = Peak(amplitude=0.8, timestamp=timestamp, duration=25)
        
        assert peak.amplitude == 0.8
        assert peak.timestamp == timestamp
        assert peak.duration == 25
    
    def test_peak_negative_amplitude(self):
        """Test that negative amplitude raises error."""
        with pytest.raises(ValueError, match="amplitude must be non-negative"):
            Peak(amplitude=-0.5, timestamp=datetime.now(), duration=10)
    
    def test_peak_negative_duration(self):
        """Test that negative duration raises error."""
        with pytest.raises(ValueError, match="duration must be non-negative"):
            Peak(amplitude=0.5, timestamp=datetime.now(), duration=-10)


class TestProcessedSignal:
    """Tests for ProcessedSignal data model."""
    
    def test_create_valid_processed_signal(self):
        """Test creating a valid processed signal."""
        timestamp = datetime.now()
        peaks = [Peak(amplitude=0.7, timestamp=timestamp, duration=20)]
        filtered = np.array([0.1, 0.2, 0.3])
        
        signal = ProcessedSignal(
            energy=0.5,
            peaks=peaks,
            timestamp=timestamp,
            filtered_samples=filtered
        )
        
        assert signal.energy == 0.5
        assert signal.peaks == peaks
        assert signal.timestamp == timestamp
        assert np.array_equal(signal.filtered_samples, filtered)
    
    def test_processed_signal_negative_energy(self):
        """Test that negative energy raises error."""
        with pytest.raises(ValueError, match="energy must be non-negative"):
            ProcessedSignal(
                energy=-0.5,
                peaks=[],
                timestamp=datetime.now(),
                filtered_samples=np.array([0.1])
            )


class TestKnockEvent:
    """Tests for KnockEvent data model."""
    
    def test_create_valid_knock_event(self):
        """Test creating a valid knock event."""
        timestamp = datetime.now()
        event = KnockEvent(timestamp=timestamp, confidence=0.9, energy=0.7)
        
        assert event.timestamp == timestamp
        assert event.confidence == 0.9
        assert event.energy == 0.7
    
    def test_knock_event_invalid_confidence(self):
        """Test that confidence outside [0, 1] raises error."""
        with pytest.raises(ValueError, match="confidence must be between 0.0 and 1.0"):
            KnockEvent(timestamp=datetime.now(), confidence=1.5, energy=0.5)
        
        with pytest.raises(ValueError, match="confidence must be between 0.0 and 1.0"):
            KnockEvent(timestamp=datetime.now(), confidence=-0.1, energy=0.5)
    
    def test_knock_event_negative_energy(self):
        """Test that negative energy raises error."""
        with pytest.raises(ValueError, match="energy must be non-negative"):
            KnockEvent(timestamp=datetime.now(), confidence=0.8, energy=-0.3)


class TestSessionState:
    """Tests for SessionState data model."""
    
    def test_create_valid_session_state(self):
        """Test creating a valid session state."""
        start_time = datetime.now()
        duration = timedelta(seconds=30)
        
        state = SessionState(
            status=SessionStatus.RUNNING,
            count=5,
            start_time=start_time,
            total_duration=duration
        )
        
        assert state.status == SessionStatus.RUNNING
        assert state.count == 5
        assert state.start_time == start_time
        assert state.total_duration == duration
    
    def test_session_state_negative_count(self):
        """Test that negative count raises error."""
        with pytest.raises(ValueError, match="count must be non-negative"):
            SessionState(
                status=SessionStatus.IDLE,
                count=-1,
                start_time=None,
                total_duration=timedelta(seconds=0)
            )
    
    def test_session_state_negative_duration(self):
        """Test that negative duration raises error."""
        with pytest.raises(ValueError, match="total_duration must be non-negative"):
            SessionState(
                status=SessionStatus.IDLE,
                count=0,
                start_time=None,
                total_duration=timedelta(seconds=-10)
            )


class TestConfiguration:
    """Tests for Configuration data model."""
    
    def test_create_default_configuration(self):
        """Test creating configuration with default values."""
        config = Configuration()
        
        assert config.sample_rate == 44100
        assert config.buffer_size == 2048
        assert config.detection_threshold == 0.3
        assert config.minimum_interval == 50
        assert config.high_pass_cutoff == 80.0
    
    def test_create_custom_configuration(self):
        """Test creating configuration with custom values."""
        config = Configuration(
            sample_rate=48000,
            buffer_size=1024,
            detection_threshold=0.5,
            minimum_interval=100,
            high_pass_cutoff=100.0
        )
        
        assert config.sample_rate == 48000
        assert config.buffer_size == 1024
        assert config.detection_threshold == 0.5
        assert config.minimum_interval == 100
        assert config.high_pass_cutoff == 100.0
    
    def test_configuration_invalid_sample_rate(self):
        """Test that sample rate outside valid range raises error."""
        with pytest.raises(ValueError, match="sample_rate must be between 16000 and 48000"):
            Configuration(sample_rate=10000)
        
        with pytest.raises(ValueError, match="sample_rate must be between 16000 and 48000"):
            Configuration(sample_rate=50000)
    
    def test_configuration_invalid_threshold(self):
        """Test that threshold outside [0, 1] raises error."""
        with pytest.raises(ValueError, match="detection_threshold must be between 0.0 and 1.0"):
            Configuration(detection_threshold=1.5)
        
        with pytest.raises(ValueError, match="detection_threshold must be between 0.0 and 1.0"):
            Configuration(detection_threshold=-0.1)
    
    def test_configuration_negative_buffer_size(self):
        """Test that negative buffer size raises error."""
        with pytest.raises(ValueError, match="buffer_size must be positive"):
            Configuration(buffer_size=-1)
    
    def test_configuration_negative_minimum_interval(self):
        """Test that negative minimum interval raises error."""
        with pytest.raises(ValueError, match="minimum_interval must be non-negative"):
            Configuration(minimum_interval=-10)
    
    def test_configuration_negative_cutoff(self):
        """Test that negative high pass cutoff raises error."""
        with pytest.raises(ValueError, match="high_pass_cutoff must be positive"):
            Configuration(high_pass_cutoff=-50.0)
