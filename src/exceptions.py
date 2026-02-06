"""Custom exceptions for the Knock Counter application."""


class KnockCounterError(Exception):
    """Base exception for Knock Counter errors."""
    pass


class AudioDeviceError(KnockCounterError):
    """Exception raised for audio device related errors."""
    pass


class AudioDeviceNotFoundError(AudioDeviceError):
    """Exception raised when audio device is not found or unavailable."""
    pass


class AudioDeviceDisconnectedError(AudioDeviceError):
    """Exception raised when audio device disconnects during operation."""
    pass


class AudioPermissionError(AudioDeviceError):
    """Exception raised when microphone access permission is denied."""
    pass


class AudioConfigurationError(AudioDeviceError):
    """Exception raised for invalid audio configuration."""
    pass


class AudioProcessingError(KnockCounterError):
    """Exception raised for audio processing errors."""
    pass


class BufferError(AudioProcessingError):
    """Exception raised for buffer overflow/underflow errors."""
    pass


class InvalidInputError(KnockCounterError):
    """Exception raised for invalid user input."""
    pass
