"""Knock detection component for the Knock Counter application."""

import logging
from datetime import datetime, timedelta
from typing import Optional, List
import numpy as np
from src.models import ProcessedSignal, KnockEvent, AudioBuffer
from src.exceptions import InvalidInputError

# Configure logger for this module
logger = logging.getLogger(__name__)


class KnockDetector:
    """Detects knock events from processed audio signals.
    
    This class uses threshold-based detection to identify knock events
    from processed audio signals. It implements debouncing to prevent
    double-counting and validates knock characteristics.
    """
    
    def __init__(self, threshold: float = 0.3, minimum_interval_ms: int = 50):
        """Initialize KnockDetector with configuration.
        
        Args:
            threshold: Detection threshold for knock energy (0.0-1.0, default: 0.3)
            minimum_interval_ms: Minimum milliseconds between knocks (default: 50)
            
        Raises:
            InvalidInputError: If threshold is not between 0.0 and 1.0
            InvalidInputError: If minimum_interval_ms is negative
        """
        if not 0.0 <= threshold <= 1.0:
            logger.error(f"Invalid threshold: {threshold}")
            raise InvalidInputError("threshold must be between 0.0 and 1.0")
        if minimum_interval_ms < 0:
            logger.error(f"Invalid minimum_interval_ms: {minimum_interval_ms}")
            raise InvalidInputError("minimum_interval_ms must be non-negative")
        
        self._threshold = threshold
        self._minimum_interval_ms = minimum_interval_ms
        self._last_knock_time: Optional[datetime] = None
        logger.info(f"KnockDetector initialized with threshold={threshold}, interval={minimum_interval_ms}ms")
    
    def detect_knock(self, signal: ProcessedSignal) -> Optional[KnockEvent]:
        """Identify knock events from processed audio signal.
        
        This method analyzes the processed signal to determine if a knock
        event has occurred. It checks:
        1. Signal energy exceeds threshold
        2. Sufficient time has passed since last knock (debouncing)
        3. Knock characteristics are valid (sharp attack, short duration)
        
        Args:
            signal: ProcessedSignal containing energy and peaks
            
        Returns:
            KnockEvent if a knock is detected, None otherwise
            
        Raises:
            InvalidInputError: If signal is invalid
        """
        if signal is None:
            logger.error("Received None signal")
            raise InvalidInputError("signal cannot be None")
        
        if signal.energy < 0:
            logger.warning(f"Negative energy value: {signal.energy}")
            return None
        
        # Check if signal energy exceeds threshold
        if signal.energy < self._threshold:
            logger.debug(f"Energy {signal.energy:.4f} below threshold {self._threshold}")
            return None
        
        # Check debouncing - enforce minimum interval since last knock
        if self._last_knock_time is not None:
            time_since_last_knock = signal.timestamp - self._last_knock_time
            if time_since_last_knock < timedelta(milliseconds=self._minimum_interval_ms):
                logger.debug(f"Knock rejected by debouncing: {time_since_last_knock.total_seconds()*1000:.1f}ms since last")
                return None
        
        # Validate knock characteristics using peaks
        if not self._validate_knock_characteristics(signal):
            logger.debug("Signal failed knock characteristic validation")
            return None
        
        # Knock detected - update last knock time
        self._last_knock_time = signal.timestamp
        
        # Calculate confidence based on how much energy exceeds threshold
        # Confidence ranges from 0.5 (just above threshold) to 1.0 (very strong)
        confidence = min(1.0, 0.5 + (signal.energy - self._threshold) / (2 * self._threshold))
        
        logger.info(f"Knock detected: energy={signal.energy:.4f}, confidence={confidence:.2f}")
        
        return KnockEvent(
            timestamp=signal.timestamp,
            confidence=confidence,
            energy=signal.energy
        )
    
    def _validate_knock_characteristics(self, signal: ProcessedSignal) -> bool:
        """Validate that signal has knock-like characteristics.
        
        A valid knock should have:
        - At least one peak (sharp attack)
        - Short duration (typically 10-30ms)
        
        Args:
            signal: ProcessedSignal to validate
            
        Returns:
            True if signal has knock characteristics, False otherwise
        """
        # Must have at least one peak (sharp attack)
        if len(signal.peaks) == 0:
            return False
        
        # Check that at least one peak has short duration (< 50ms)
        # This validates sharp attack and short duration
        has_short_peak = any(peak.duration < 50 for peak in signal.peaks)
        
        return has_short_peak
    
    def set_threshold(self, threshold: float) -> None:
        """Set the detection threshold.
        
        Args:
            threshold: New threshold value (0.0-1.0)
            
        Raises:
            InvalidInputError: If threshold is not between 0.0 and 1.0
        """
        if not 0.0 <= threshold <= 1.0:
            logger.error(f"Invalid threshold: {threshold}")
            raise InvalidInputError("threshold must be between 0.0 and 1.0")
        
        logger.info(f"Threshold changed from {self._threshold} to {threshold}")
        self._threshold = threshold
    
    def get_threshold(self) -> float:
        """Get the current detection threshold.
        
        Returns:
            Current threshold value
        """
        return self._threshold
    
    def set_minimum_interval(self, interval_ms: int) -> None:
        """Set the minimum interval between knock detections.
        
        This controls the debouncing behavior to prevent double-counting.
        
        Args:
            interval_ms: Minimum milliseconds between knocks
            
        Raises:
            InvalidInputError: If interval_ms is negative
        """
        if interval_ms < 0:
            logger.error(f"Invalid interval_ms: {interval_ms}")
            raise InvalidInputError("interval_ms must be non-negative")
        
        logger.info(f"Minimum interval changed from {self._minimum_interval_ms}ms to {interval_ms}ms")
        self._minimum_interval_ms = interval_ms
    
    def get_minimum_interval(self) -> int:
        """Get the current minimum interval setting.
        
        Returns:
            Minimum interval in milliseconds
        """
        return self._minimum_interval_ms
    
    def reset(self) -> None:
        """Reset the detector state.
        
        Clears the last knock timestamp, allowing immediate detection
        of the next knock regardless of timing.
        """
        logger.debug("Detector state reset")
        self._last_knock_time = None
    
    def calibrate(self, samples: List[ProcessedSignal]) -> float:
        """Calibrate detection threshold using sample audio signals.
        
        Analyzes a collection of processed audio signals to determine an
        optimal detection threshold. The calibration process:
        1. Collects energy values from all samples
        2. Calculates statistical measures (mean, std, max)
        3. Sets threshold to mean + 2*std (captures ~95% of noise)
        4. Ensures threshold is within valid range [0.0, 1.0]
        
        Args:
            samples: List of ProcessedSignal objects from calibration audio
            
        Returns:
            Calibrated threshold value (0.0-1.0)
            
        Raises:
            InvalidInputError: If samples list is empty or invalid
        """
        if not samples or len(samples) == 0:
            logger.error("Cannot calibrate with empty samples list")
            raise InvalidInputError("samples list cannot be empty")
        
        try:
            # Extract energy values from all samples
            energy_values = [s.energy for s in samples if s is not None and s.energy >= 0]
            
            if len(energy_values) == 0:
                logger.error("No valid energy values in samples")
                raise InvalidInputError("samples contain no valid energy values")
            
            # Calculate statistics
            energy_array = np.array(energy_values)
            mean_energy = np.mean(energy_array)
            std_energy = np.std(energy_array)
            max_energy = np.max(energy_array)
            
            logger.info(f"Calibration stats: mean={mean_energy:.4f}, std={std_energy:.4f}, max={max_energy:.4f}")
            
            # Set threshold to mean + 2*std (captures ~95% of background noise)
            # This ensures we're above typical noise but can still detect knocks
            calibrated_threshold = mean_energy + (2.0 * std_energy)
            
            # Ensure threshold is within valid range
            calibrated_threshold = max(0.05, min(0.95, calibrated_threshold))
            
            # If calibrated threshold is very low, use a reasonable minimum
            if calibrated_threshold < 0.1:
                logger.warning(f"Calibrated threshold {calibrated_threshold:.4f} is very low, using 0.1")
                calibrated_threshold = 0.1
            
            logger.info(f"Calibrated threshold: {calibrated_threshold:.4f}")
            
            return float(calibrated_threshold)
            
        except Exception as e:
            logger.error(f"Error during calibration: {e}")
            # Return a safe default threshold on error
            return 0.3
