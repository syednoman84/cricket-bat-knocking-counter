"""Unit tests for AudioCapture component."""

import pytest
import numpy as np
from unittest.mock import Mock, MagicMock, patch
from src.audio_capture import AudioCapture
from src.models import AudioBuffer
from src.exceptions import (
    AudioDeviceNotFoundError,
    AudioDeviceDisconnectedError,
    AudioPermissionError,
    AudioConfigurationError,
    BufferError,
)


class TestAudioCaptureInitialization:
    """Test AudioCapture initialization."""
    
    def test_initialize_with_default_parameters(self):
        """Test initialization with default sample rate and buffer size."""
        with patch('src.audio_capture.pyaudio.PyAudio') as mock_pyaudio:
            mock_pa_instance = Mock()
            mock_pyaudio.return_value = mock_pa_instance
            mock_pa_instance.get_default_input_device_info.return_value = {
                'index': 0,
                'maxInputChannels': 2
            }
            mock_pa_instance.is_format_supported.return_value = True
            
            capture = AudioCapture()
            capture.initialize()
            
            assert capture._sample_rate == 44100
            assert capture._buffer_size == 2048
            assert capture._is_initialized is True
    
    def test_initialize_with_custom_parameters(self):
        """Test initialization with custom sample rate and buffer size."""
        with patch('src.audio_capture.pyaudio.PyAudio') as mock_pyaudio:
            mock_pa_instance = Mock()
            mock_pyaudio.return_value = mock_pa_instance
            mock_pa_instance.get_default_input_device_info.return_value = {
                'index': 0,
                'maxInputChannels': 2
            }
            mock_pa_instance.is_format_supported.return_value = True
            
            capture = AudioCapture()
            capture.initialize(sample_rate=48000, buffer_size=1024)
            
            assert capture._sample_rate == 48000
            assert capture._buffer_size == 1024
    
    def test_initialize_invalid_sample_rate_too_low(self):
        """Test initialization fails with sample rate below minimum."""
        capture = AudioCapture()
        
        with pytest.raises(AudioConfigurationError) as exc_info:
            capture.initialize(sample_rate=8000)
        
        assert "Sample rate must be between 16000 and 48000" in str(exc_info.value)
    
    def test_initialize_invalid_sample_rate_too_high(self):
        """Test initialization fails with sample rate above maximum."""
        capture = AudioCapture()
        
        with pytest.raises(AudioConfigurationError) as exc_info:
            capture.initialize(sample_rate=96000)
        
        assert "Sample rate must be between 16000 and 48000" in str(exc_info.value)
    
    def test_initialize_invalid_buffer_size(self):
        """Test initialization fails with invalid buffer size."""
        capture = AudioCapture()
        
        with pytest.raises(AudioConfigurationError) as exc_info:
            capture.initialize(buffer_size=-1)
        
        assert "Buffer size must be positive" in str(exc_info.value)
    
    def test_initialize_no_device_available(self):
        """Test initialization fails when no audio device is available."""
        with patch('src.audio_capture.pyaudio.PyAudio') as mock_pyaudio:
            mock_pa_instance = Mock()
            mock_pyaudio.return_value = mock_pa_instance
            mock_pa_instance.get_default_input_device_info.side_effect = OSError("No device")
            
            capture = AudioCapture()
            
            with pytest.raises(AudioDeviceNotFoundError) as exc_info:
                capture.initialize()
            
            assert "No audio input device found" in str(exc_info.value)
    
    def test_initialize_permission_denied(self):
        """Test initialization fails when microphone permission is denied."""
        with patch('src.audio_capture.pyaudio.PyAudio') as mock_pyaudio:
            mock_pyaudio.side_effect = OSError("Permission denied")
            
            capture = AudioCapture()
            
            with pytest.raises(AudioPermissionError) as exc_info:
                capture.initialize()
            
            assert "Microphone access denied" in str(exc_info.value)


class TestAudioCaptureStream:
    """Test AudioCapture stream operations."""
    
    def test_start_stream(self):
        """Test starting audio stream."""
        with patch('src.audio_capture.pyaudio.PyAudio') as mock_pyaudio:
            mock_pa_instance = Mock()
            mock_pyaudio.return_value = mock_pa_instance
            mock_pa_instance.get_default_input_device_info.return_value = {
                'index': 0,
                'maxInputChannels': 2
            }
            mock_pa_instance.is_format_supported.return_value = True
            
            mock_stream = Mock()
            mock_pa_instance.open.return_value = mock_stream
            
            capture = AudioCapture()
            capture.initialize()
            capture.start()
            
            assert capture._is_running is True
            mock_pa_instance.open.assert_called_once()
    
    def test_start_without_initialize(self):
        """Test starting stream without initialization fails."""
        capture = AudioCapture()
        
        with pytest.raises(AudioConfigurationError) as exc_info:
            capture.start()
        
        assert "not initialized" in str(exc_info.value)
    
    def test_start_already_running(self):
        """Test starting stream when already running is idempotent."""
        with patch('src.audio_capture.pyaudio.PyAudio') as mock_pyaudio:
            mock_pa_instance = Mock()
            mock_pyaudio.return_value = mock_pa_instance
            mock_pa_instance.get_default_input_device_info.return_value = {
                'index': 0,
                'maxInputChannels': 2
            }
            mock_pa_instance.is_format_supported.return_value = True
            
            mock_stream = Mock()
            mock_pa_instance.open.return_value = mock_stream
            
            capture = AudioCapture()
            capture.initialize()
            capture.start()
            capture.start()  # Second call
            
            # Should only open stream once
            assert mock_pa_instance.open.call_count == 1
    
    def test_stop_stream(self):
        """Test stopping audio stream."""
        with patch('src.audio_capture.pyaudio.PyAudio') as mock_pyaudio:
            mock_pa_instance = Mock()
            mock_pyaudio.return_value = mock_pa_instance
            mock_pa_instance.get_default_input_device_info.return_value = {
                'index': 0,
                'maxInputChannels': 2
            }
            mock_pa_instance.is_format_supported.return_value = True
            
            mock_stream = Mock()
            mock_stream.is_active.return_value = True
            mock_pa_instance.open.return_value = mock_stream
            
            capture = AudioCapture()
            capture.initialize()
            capture.start()
            capture.stop()
            
            assert capture._is_running is False
            mock_stream.stop_stream.assert_called_once()
            mock_stream.close.assert_called_once()
    
    def test_stop_when_not_running(self):
        """Test stopping stream when not running is safe."""
        capture = AudioCapture()
        capture.stop()  # Should not raise
        
        assert capture._is_running is False


class TestAudioCaptureBufferRetrieval:
    """Test AudioCapture buffer retrieval."""
    
    def test_get_next_buffer_success(self):
        """Test successfully retrieving audio buffer."""
        with patch('src.audio_capture.pyaudio.PyAudio') as mock_pyaudio:
            mock_pa_instance = Mock()
            mock_pyaudio.return_value = mock_pa_instance
            mock_pa_instance.get_default_input_device_info.return_value = {
                'index': 0,
                'maxInputChannels': 2
            }
            mock_pa_instance.is_format_supported.return_value = True
            
            # Create mock audio data
            mock_samples = np.random.randn(2048).astype(np.float32)
            mock_stream = Mock()
            mock_stream.read.return_value = mock_samples.tobytes()
            mock_pa_instance.open.return_value = mock_stream
            
            capture = AudioCapture()
            capture.initialize()
            capture.start()
            
            buffer = capture.get_next_buffer()
            
            assert isinstance(buffer, AudioBuffer)
            assert len(buffer.samples) == 2048
            assert buffer.sample_rate == 44100
            assert buffer.channel_count == 1
    
    def test_get_next_buffer_without_start(self):
        """Test getting buffer without starting stream fails."""
        with patch('src.audio_capture.pyaudio.PyAudio') as mock_pyaudio:
            mock_pa_instance = Mock()
            mock_pyaudio.return_value = mock_pa_instance
            mock_pa_instance.get_default_input_device_info.return_value = {
                'index': 0,
                'maxInputChannels': 2
            }
            mock_pa_instance.is_format_supported.return_value = True
            
            capture = AudioCapture()
            capture.initialize()
            
            with pytest.raises(AudioConfigurationError) as exc_info:
                capture.get_next_buffer()
            
            assert "not running" in str(exc_info.value)
    
    def test_get_next_buffer_device_disconnected(self):
        """Test getting buffer when device disconnects."""
        with patch('src.audio_capture.pyaudio.PyAudio') as mock_pyaudio:
            mock_pa_instance = Mock()
            mock_pyaudio.return_value = mock_pa_instance
            mock_pa_instance.get_default_input_device_info.return_value = {
                'index': 0,
                'maxInputChannels': 2
            }
            mock_pa_instance.is_format_supported.return_value = True
            
            mock_stream = Mock()
            mock_stream.read.side_effect = OSError("Device disconnected")
            mock_pa_instance.open.return_value = mock_stream
            
            capture = AudioCapture()
            capture.initialize()
            capture.start()
            
            with pytest.raises(AudioDeviceDisconnectedError) as exc_info:
                capture.get_next_buffer()
            
            assert "disconnected" in str(exc_info.value).lower()
            assert capture._is_running is False


class TestAudioCaptureDeviceQuery:
    """Test AudioCapture device query methods."""
    
    def test_is_device_available_true(self):
        """Test device availability check returns True when device exists."""
        with patch('src.audio_capture.pyaudio.PyAudio') as mock_pyaudio:
            mock_pa_instance = Mock()
            mock_pyaudio.return_value = mock_pa_instance
            mock_pa_instance.get_default_input_device_info.return_value = {
                'index': 0,
                'maxInputChannels': 2
            }
            
            capture = AudioCapture()
            capture._pyaudio = mock_pa_instance
            
            assert capture.is_device_available() is True
    
    def test_is_device_available_false(self):
        """Test device availability check returns False when no device."""
        with patch('src.audio_capture.pyaudio.PyAudio') as mock_pyaudio:
            mock_pa_instance = Mock()
            mock_pyaudio.return_value = mock_pa_instance
            mock_pa_instance.get_default_input_device_info.side_effect = OSError("No device")
            
            capture = AudioCapture()
            capture._pyaudio = mock_pa_instance
            
            assert capture.is_device_available() is False
    
    def test_get_supported_sample_rates(self):
        """Test querying supported sample rates."""
        with patch('src.audio_capture.pyaudio.PyAudio') as mock_pyaudio:
            mock_pa_instance = Mock()
            mock_pyaudio.return_value = mock_pa_instance
            mock_pa_instance.get_default_input_device_info.return_value = {
                'index': 0,
                'maxInputChannels': 2
            }
            # Simulate only 44100 and 48000 are supported
            def is_format_supported(rate, **kwargs):
                return rate in [44100, 48000]
            
            mock_pa_instance.is_format_supported.side_effect = is_format_supported
            
            capture = AudioCapture()
            capture.initialize()
            
            supported = capture.get_supported_sample_rates()
            
            assert 44100 in supported
            assert 48000 in supported
            assert 16000 not in supported
    
    def test_get_supported_sample_rates_no_device(self):
        """Test querying sample rates when no device available."""
        with patch('src.audio_capture.pyaudio.PyAudio') as mock_pyaudio:
            mock_pa_instance = Mock()
            mock_pyaudio.return_value = mock_pa_instance
            mock_pa_instance.get_default_input_device_info.side_effect = OSError("No device")
            
            capture = AudioCapture()
            capture._pyaudio = mock_pa_instance
            
            with pytest.raises(AudioDeviceNotFoundError):
                capture.get_supported_sample_rates()
