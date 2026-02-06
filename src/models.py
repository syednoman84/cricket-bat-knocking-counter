"""Data models for the Knock Counter application."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import List, Optional
import numpy as np


class SessionStatus(Enum):
    """Session status enumeration."""
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"


@dataclass(frozen=True)
class AudioBuffer:
    """Audio buffer containing captured audio samples.
    
    Attributes:
        samples: Audio sample values (-1.0 to 1.0)
        sample_rate: Samples per second
        timestamp: Capture time
        channel_count: Number of audio channels (typically 1 for mono)
    """
    samples: np.ndarray
    sample_rate: int
    timestamp: datetime
    channel_count: int = 1
    
    def __post_init__(self):
        """Validate audio buffer data."""
        if not isinstance(self.samples, np.ndarray):
            raise TypeError("samples must be a numpy array")
        if self.sample_rate <= 0:
            raise ValueError("sample_rate must be positive")
        if self.channel_count <= 0:
            raise ValueError("channel_count must be positive")


@dataclass(frozen=True)
class Peak:
    """Detected energy peak in audio signal.
    
    Attributes:
        amplitude: Peak energy value
        timestamp: Time of peak
        duration: Peak duration in milliseconds
    """
    amplitude: float
    timestamp: datetime
    duration: int
    
    def __post_init__(self):
        """Validate peak data."""
        if self.amplitude < 0:
            raise ValueError("amplitude must be non-negative")
        if self.duration < 0:
            raise ValueError("duration must be non-negative")


@dataclass(frozen=True)
class ProcessedSignal:
    """Processed audio signal with extracted features.
    
    Attributes:
        energy: RMS energy level
        peaks: Detected energy peaks
        timestamp: Processing time
        filtered_samples: High-pass filtered audio
    """
    energy: float
    peaks: List[Peak]
    timestamp: datetime
    filtered_samples: np.ndarray
    
    def __post_init__(self):
        """Validate processed signal data."""
        if self.energy < 0:
            raise ValueError("energy must be non-negative")
        if not isinstance(self.filtered_samples, np.ndarray):
            raise TypeError("filtered_samples must be a numpy array")


@dataclass(frozen=True)
class KnockEvent:
    """Detected knock event.
    
    Attributes:
        timestamp: Time of knock detection
        confidence: Detection confidence (0.0-1.0)
        energy: Knock energy level
    """
    timestamp: datetime
    confidence: float
    energy: float
    
    def __post_init__(self):
        """Validate knock event data."""
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be between 0.0 and 1.0")
        if self.energy < 0:
            raise ValueError("energy must be non-negative")


@dataclass(frozen=True)
class SessionState:
    """Current session state.
    
    Attributes:
        status: Session status (Idle, Running, Paused)
        count: Current knock count
        start_time: Session start time (None if not started)
        total_duration: Cumulative running time
    """
    status: SessionStatus
    count: int
    start_time: Optional[datetime]
    total_duration: timedelta
    
    def __post_init__(self):
        """Validate session state data."""
        if self.count < 0:
            raise ValueError("count must be non-negative")
        if not isinstance(self.total_duration, timedelta):
            raise TypeError("total_duration must be a timedelta")
        if self.total_duration.total_seconds() < 0:
            raise ValueError("total_duration must be non-negative")


@dataclass(frozen=True)
class Configuration:
    """Application configuration parameters.
    
    Attributes:
        sample_rate: Audio sample rate (default: 44100)
        buffer_size: Audio buffer size (default: 2048)
        detection_threshold: Knock detection threshold (default: 0.3)
        minimum_interval: Minimum ms between knocks (default: 50)
        high_pass_cutoff: High-pass filter cutoff Hz (default: 80)
    """
    sample_rate: int = 44100
    buffer_size: int = 2048
    detection_threshold: float = 0.3
    minimum_interval: int = 50
    high_pass_cutoff: float = 80.0
    
    def __post_init__(self):
        """Validate configuration parameters."""
        if not 16000 <= self.sample_rate <= 48000:
            raise ValueError("sample_rate must be between 16000 and 48000")
        if self.buffer_size <= 0:
            raise ValueError("buffer_size must be positive")
        if not 0.0 <= self.detection_threshold <= 1.0:
            raise ValueError("detection_threshold must be between 0.0 and 1.0")
        if self.minimum_interval < 0:
            raise ValueError("minimum_interval must be non-negative")
        if self.high_pass_cutoff <= 0:
            raise ValueError("high_pass_cutoff must be positive")
