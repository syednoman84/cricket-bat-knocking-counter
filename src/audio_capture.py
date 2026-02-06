"""Audio capture component for the Knock Counter application."""

import pyaudio
import numpy as np
import logging
from datetime import datetime
from typing import List, Optional
from src.models import AudioBuffer
from src.exceptions import (
    AudioDeviceNotFoundError,
    AudioDeviceDisconnectedError,
    AudioPermissionError,
    AudioConfigurationError,
    BufferError,
)

# Configure logger for this module
logger = logging.getLogger(__name__)


class AudioCapture:
    """Captures audio from the system microphone in real-time.
    
    This class interfaces with PyAudio to capture audio input from the default
    microphone device. It provides methods to initialize, start, stop, and
    retrieve audio buffers for processing.
    """
    
    def __init__(self):
        """Initialize AudioCapture instance."""
        self._pyaudio: Optional[pyaudio.PyAudio] = None
        self._stream: Optional[pyaudio.Stream] = None
        self._sample_rate: int = 44100
        self._buffer_size: int = 2048
        self._channels: int = 1
        self._format = pyaudio.paFloat32
        self._is_initialized: bool = False
        self._is_running: bool = False
        self._reconnect_attempts: int = 0
        self._max_reconnect_attempts: int = 3
        logger.info("AudioCapture instance created")
    
    def initialize(self, sample_rate: int = 44100, buffer_size: int = 2048) -> None:
        """Initialize the audio capture with specified parameters.
        
        Args:
            sample_rate: Audio sample rate in Hz (default: 44100)
            buffer_size: Number of samples per buffer (default: 2048)
            
        Raises:
            AudioConfigurationError: If sample rate or buffer size is invalid
            AudioDeviceNotFoundError: If no audio device is available
            AudioPermissionError: If microphone access is denied
        """
        logger.info(f"Initializing AudioCapture with sample_rate={sample_rate}, buffer_size={buffer_size}")
        
        # Validate parameters
        if not 16000 <= sample_rate <= 48000:
            logger.error(f"Invalid sample rate: {sample_rate}")
            raise AudioConfigurationError(
                f"Sample rate must be between 16000 and 48000 Hz, got {sample_rate}"
            )
        if buffer_size <= 0:
            logger.error(f"Invalid buffer size: {buffer_size}")
            raise AudioConfigurationError(
                f"Buffer size must be positive, got {buffer_size}"
            )
        
        self._sample_rate = sample_rate
        self._buffer_size = buffer_size
        
        try:
            # Initialize PyAudio
            self._pyaudio = pyaudio.PyAudio()
            logger.debug("PyAudio initialized successfully")
            
            # Check if device is available
            if not self.is_device_available():
                logger.error("No audio input device found")
                raise AudioDeviceNotFoundError(
                    "No audio input device found. Please connect a microphone."
                )
            
            # Verify sample rate is supported
            supported_rates = self.get_supported_sample_rates()
            if sample_rate not in supported_rates:
                logger.error(f"Sample rate {sample_rate} not supported. Supported: {supported_rates}")
                raise AudioConfigurationError(
                    f"Sample rate {sample_rate} Hz is not supported by the device. "
                    f"Supported rates: {supported_rates}"
                )
            
            self._is_initialized = True
            self._reconnect_attempts = 0
            logger.info("AudioCapture initialized successfully")
            
        except OSError as e:
            # Handle permission errors
            if "Permission denied" in str(e) or "Unapproved" in str(e):
                logger.error(f"Microphone permission denied: {e}")
                raise AudioPermissionError(
                    "Microphone access denied. Please grant permission to access the microphone."
                ) from e
            logger.error(f"Failed to initialize audio device: {e}")
            raise AudioDeviceNotFoundError(
                f"Failed to initialize audio device: {e}"
            ) from e
    
    def start(self) -> None:
        """Start capturing audio from the microphone.
        
        Raises:
            AudioDeviceError: If audio capture is not initialized
            AudioDeviceNotFoundError: If audio device is unavailable
        """
        if not self._is_initialized:
            logger.error("Attempted to start audio capture before initialization")
            raise AudioConfigurationError(
                "Audio capture not initialized. Call initialize() first."
            )
        
        if self._is_running:
            logger.debug("Audio capture already running")
            return  # Already running
        
        try:
            logger.info("Starting audio stream")
            # Open audio stream
            self._stream = self._pyaudio.open(
                format=self._format,
                channels=self._channels,
                rate=self._sample_rate,
                input=True,
                frames_per_buffer=self._buffer_size,
                stream_callback=None,  # Use blocking mode
            )
            
            self._is_running = True
            self._reconnect_attempts = 0
            logger.info("Audio stream started successfully")
            
        except OSError as e:
            logger.error(f"Failed to start audio stream: {e}")
            raise AudioDeviceNotFoundError(
                f"Failed to start audio stream: {e}"
            ) from e
    
    def stop(self) -> None:
        """Stop capturing audio and close the audio stream.
        
        This method safely closes the audio stream and releases resources.
        The count is preserved and can be resumed later.
        """
        if not self._is_running:
            logger.debug("Audio capture already stopped")
            return  # Already stopped
        
        try:
            logger.info("Stopping audio stream")
            if self._stream is not None:
                if self._stream.is_active():
                    self._stream.stop_stream()
                self._stream.close()
                self._stream = None
            
            self._is_running = False
            logger.info("Audio stream stopped successfully")
            
        except Exception as e:
            # Log error but don't raise - we want to ensure cleanup happens
            logger.warning(f"Error while stopping audio stream: {e}")
            self._is_running = False
    
    def get_next_buffer(self) -> AudioBuffer:
        """Retrieve the next audio buffer from the microphone.
        
        Returns:
            AudioBuffer containing captured audio samples
            
        Raises:
            AudioDeviceError: If audio capture is not running
            AudioDeviceDisconnectedError: If device disconnects during capture
            BufferError: If buffer overflow or other buffer error occurs
        """
        if not self._is_running:
            logger.error("Attempted to get buffer when audio capture not running")
            raise AudioConfigurationError(
                "Audio capture not running. Call start() first."
            )
        
        if self._stream is None:
            logger.error("Audio stream is None, device may have disconnected")
            raise AudioDeviceDisconnectedError(
                "Audio stream is not available. Device may have disconnected."
            )
        
        try:
            # Read audio data from stream
            raw_data = self._stream.read(
                self._buffer_size,
                exception_on_overflow=False  # Don't raise on overflow
            )
            
            # Convert bytes to numpy array
            samples = np.frombuffer(raw_data, dtype=np.float32)
            
            # Create AudioBuffer with current timestamp
            buffer = AudioBuffer(
                samples=samples,
                sample_rate=self._sample_rate,
                timestamp=datetime.now(),
                channel_count=self._channels,
            )
            
            logger.debug(f"Retrieved audio buffer with {len(samples)} samples")
            return buffer
            
        except OSError as e:
            # Device disconnected or became unavailable
            logger.error(f"Audio device disconnected during capture: {e}")
            self._is_running = False
            
            # Attempt automatic reconnection
            if self._reconnect_attempts < self._max_reconnect_attempts:
                logger.info(f"Attempting reconnection (attempt {self._reconnect_attempts + 1}/{self._max_reconnect_attempts})")
                try:
                    self._attempt_reconnect()
                    logger.info("Reconnection successful")
                    # Retry getting buffer after reconnection
                    return self.get_next_buffer()
                except Exception as reconnect_error:
                    logger.error(f"Reconnection failed: {reconnect_error}")
                    self._reconnect_attempts += 1
            
            raise AudioDeviceDisconnectedError(
                f"Audio device disconnected during capture: {e}"
            ) from e
        except Exception as e:
            logger.error(f"Error reading audio buffer: {e}")
            raise BufferError(
                f"Error reading audio buffer: {e}"
            ) from e
    
    def _attempt_reconnect(self) -> None:
        """Attempt to reconnect to the audio device.
        
        This is called automatically when device disconnection is detected.
        
        Raises:
            AudioDeviceNotFoundError: If reconnection fails
        """
        logger.info("Attempting to reconnect audio device")
        
        # Clean up existing stream
        if self._stream is not None:
            try:
                self._stream.close()
            except:
                pass
            self._stream = None
        
        # Reinitialize PyAudio
        if self._pyaudio is not None:
            try:
                self._pyaudio.terminate()
            except:
                pass
        
        self._pyaudio = pyaudio.PyAudio()
        
        # Check if device is available
        if not self.is_device_available():
            raise AudioDeviceNotFoundError("Audio device not available for reconnection")
        
        # Restart the stream
        self._stream = self._pyaudio.open(
            format=self._format,
            channels=self._channels,
            rate=self._sample_rate,
            input=True,
            frames_per_buffer=self._buffer_size,
            stream_callback=None,
        )
        
        self._is_running = True
        self._reconnect_attempts += 1
    
    def is_device_available(self) -> bool:
        """Check if an audio input device is available.
        
        Returns:
            True if at least one audio input device is available, False otherwise
        """
        if self._pyaudio is None:
            return False
        
        try:
            # Get default input device info
            device_info = self._pyaudio.get_default_input_device_info()
            return device_info is not None and device_info['maxInputChannels'] > 0
        except (OSError, IOError):
            return False
    
    def get_supported_sample_rates(self) -> List[int]:
        """Query the device for supported sample rates.
        
        Returns:
            List of supported sample rates in Hz
            
        Raises:
            AudioDeviceNotFoundError: If no audio device is available
        """
        if self._pyaudio is None:
            raise AudioConfigurationError(
                "Audio capture not initialized. Call initialize() first."
            )
        
        if not self.is_device_available():
            raise AudioDeviceNotFoundError(
                "No audio input device found."
            )
        
        # Common sample rates to test
        standard_rates = [16000, 22050, 32000, 44100, 48000]
        supported_rates = []
        
        try:
            device_info = self._pyaudio.get_default_input_device_info()
            device_index = device_info['index']
            
            for rate in standard_rates:
                try:
                    # Check if this rate is supported
                    is_supported = self._pyaudio.is_format_supported(
                        rate,
                        input_device=device_index,
                        input_channels=self._channels,
                        input_format=self._format,
                    )
                    if is_supported:
                        supported_rates.append(rate)
                except ValueError:
                    # Rate not supported
                    continue
            
            return supported_rates
            
        except Exception as e:
            raise AudioDeviceNotFoundError(
                f"Failed to query supported sample rates: {e}"
            ) from e
    
    def __del__(self):
        """Cleanup resources when object is destroyed."""
        logger.debug("AudioCapture cleanup")
        self.stop()
        if self._pyaudio is not None:
            try:
                self._pyaudio.terminate()
            except:
                pass
