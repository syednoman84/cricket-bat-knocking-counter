"""Signal processing component for the Knock Counter application."""

import numpy as np
import logging
from datetime import datetime
from scipy import signal
from typing import List
from src.models import AudioBuffer, ProcessedSignal, Peak
from src.exceptions import AudioProcessingError, InvalidInputError

# Configure logger for this module
logger = logging.getLogger(__name__)


class SignalProcessor:
    """Processes raw audio data to extract features for knock detection.
    
    This class applies filtering and analysis to audio buffers to prepare
    them for knock detection. It performs high-pass filtering to remove
    low-frequency noise, calculates signal energy, and detects peaks.
    """
    
    def __init__(self, high_pass_cutoff: float = 80.0):
        """Initialize SignalProcessor with configuration.
        
        Args:
            high_pass_cutoff: High-pass filter cutoff frequency in Hz (default: 80.0)
            
        Raises:
            InvalidInputError: If high_pass_cutoff is invalid
        """
        if high_pass_cutoff <= 0:
            logger.error(f"Invalid high_pass_cutoff: {high_pass_cutoff}")
            raise InvalidInputError("high_pass_cutoff must be positive")
        
        self._high_pass_cutoff = high_pass_cutoff
        logger.info(f"SignalProcessor initialized with cutoff={high_pass_cutoff}Hz")
    
    def process_buffer(self, buffer: AudioBuffer) -> ProcessedSignal:
        """Process an audio buffer to extract features.
        
        This method applies the complete processing pipeline:
        1. Apply high-pass filter to remove low-frequency noise
        2. Calculate signal energy using RMS
        3. Detect energy peaks in the signal
        
        Args:
            buffer: AudioBuffer containing raw audio samples
            
        Returns:
            ProcessedSignal with extracted features
            
        Raises:
            InvalidInputError: If buffer is invalid
            AudioProcessingError: If processing fails
        """
        # Validate input
        if buffer is None:
            logger.error("Received None buffer")
            raise InvalidInputError("buffer cannot be None")
        
        if not isinstance(buffer.samples, np.ndarray):
            logger.error(f"Invalid buffer samples type: {type(buffer.samples)}")
            raise InvalidInputError("buffer.samples must be a numpy array")
        
        if buffer.sample_rate <= 0:
            logger.error(f"Invalid sample rate: {buffer.sample_rate}")
            raise InvalidInputError("buffer.sample_rate must be positive")
        
        try:
            logger.debug(f"Processing buffer with {len(buffer.samples)} samples")
            
            # Apply high-pass filter
            filtered_samples = self.apply_high_pass_filter(buffer, self._high_pass_cutoff)
            
            # Create filtered buffer for energy calculation
            filtered_buffer = AudioBuffer(
                samples=filtered_samples,
                sample_rate=buffer.sample_rate,
                timestamp=buffer.timestamp,
                channel_count=buffer.channel_count
            )
            
            # Calculate energy
            energy = self.calculate_energy(filtered_buffer)
            
            # Detect peaks (using a simple threshold-based approach)
            peaks = self.detect_peaks(
                ProcessedSignal(
                    energy=energy,
                    peaks=[],
                    timestamp=datetime.now(),
                    filtered_samples=filtered_samples
                ),
                threshold=energy * 0.5  # Use half of RMS energy as peak threshold
            )
            
            # Create and return ProcessedSignal
            result = ProcessedSignal(
                energy=energy,
                peaks=peaks,
                timestamp=datetime.now(),
                filtered_samples=filtered_samples
            )
            
            logger.debug(f"Processed signal: energy={energy:.4f}, peaks={len(peaks)}")
            return result
            
        except InvalidInputError:
            # Re-raise validation errors
            raise
        except Exception as e:
            logger.error(f"Error processing buffer: {e}")
            # Return a safe default signal on processing error
            logger.warning("Returning empty ProcessedSignal due to processing error")
            return ProcessedSignal(
                energy=0.0,
                peaks=[],
                timestamp=datetime.now(),
                filtered_samples=np.array([], dtype=np.float32)
            )
    
    def calculate_energy(self, buffer: AudioBuffer) -> float:
        """Calculate signal energy using RMS (Root Mean Square).
        
        RMS energy is calculated over the entire buffer, providing a measure
        of the signal's overall power level.
        
        Args:
            buffer: AudioBuffer containing audio samples
            
        Returns:
            RMS energy value (non-negative float)
            
        Raises:
            InvalidInputError: If buffer is invalid
        """
        if buffer is None or buffer.samples is None:
            logger.error("Invalid buffer for energy calculation")
            raise InvalidInputError("buffer and buffer.samples cannot be None")
        
        if len(buffer.samples) == 0:
            logger.debug("Empty buffer, returning zero energy")
            return 0.0
        
        try:
            # Calculate RMS: sqrt(mean(samples^2))
            rms = np.sqrt(np.mean(buffer.samples ** 2))
            
            # Handle NaN or infinite values
            if not np.isfinite(rms):
                logger.warning(f"Non-finite RMS value: {rms}, returning 0.0")
                return 0.0
            
            return float(rms)
            
        except Exception as e:
            logger.error(f"Error calculating energy: {e}")
            return 0.0
    
    def apply_high_pass_filter(self, buffer: AudioBuffer, cutoff_freq: float) -> np.ndarray:
        """Apply a high-pass filter to remove low-frequency noise.
        
        Uses a Butterworth high-pass filter to attenuate frequencies below
        the cutoff, removing rumble and handling noise.
        
        Args:
            buffer: AudioBuffer containing audio samples
            cutoff_freq: Cutoff frequency in Hz
            
        Returns:
            Filtered audio samples as numpy array
            
        Raises:
            InvalidInputError: If buffer or cutoff_freq is invalid
        """
        if buffer is None or buffer.samples is None:
            logger.error("Invalid buffer for filtering")
            raise InvalidInputError("buffer and buffer.samples cannot be None")
        
        if cutoff_freq <= 0:
            logger.error(f"Invalid cutoff frequency: {cutoff_freq}")
            raise InvalidInputError("cutoff_freq must be positive")
        
        if len(buffer.samples) == 0:
            logger.debug("Empty buffer, returning empty array")
            return buffer.samples.copy()
        
        try:
            # Design Butterworth high-pass filter
            # Normalize cutoff frequency to Nyquist frequency
            nyquist = buffer.sample_rate / 2.0
            normalized_cutoff = cutoff_freq / nyquist
            
            # Ensure normalized cutoff is in valid range (0, 1)
            if normalized_cutoff >= 1.0:
                # Cutoff is above Nyquist, return original samples
                logger.warning(f"Cutoff {cutoff_freq}Hz above Nyquist {nyquist}Hz, no filtering applied")
                return buffer.samples.copy()
            if normalized_cutoff <= 0.0:
                # Invalid cutoff, return original samples
                logger.warning(f"Invalid normalized cutoff {normalized_cutoff}, no filtering applied")
                return buffer.samples.copy()
            
            # Create 4th order Butterworth high-pass filter
            sos = signal.butter(4, normalized_cutoff, btype='high', output='sos')
            
            # Apply filter using second-order sections for numerical stability
            filtered = signal.sosfilt(sos, buffer.samples)
            
            # Check for invalid values
            if not np.all(np.isfinite(filtered)):
                logger.warning("Filter produced non-finite values, returning original samples")
                return buffer.samples.copy()
            
            return filtered
            
        except Exception as e:
            logger.error(f"Error applying high-pass filter: {e}")
            # Return original samples on error
            return buffer.samples.copy()
    
    def detect_peaks(self, processed_signal: ProcessedSignal, threshold: float) -> List[Peak]:
        """Detect energy peaks in the processed signal.
        
        Identifies local maxima in the signal that exceed the threshold,
        which may indicate knock events.
        
        Args:
            processed_signal: ProcessedSignal with filtered samples
            threshold: Minimum amplitude for peak detection
            
        Returns:
            List of detected Peak objects
            
        Raises:
            InvalidInputError: If processed_signal or threshold is invalid
        """
        if processed_signal is None:
            logger.error("Invalid processed_signal for peak detection")
            raise InvalidInputError("processed_signal cannot be None")
        
        if threshold < 0:
            logger.error(f"Invalid threshold: {threshold}")
            raise InvalidInputError("threshold must be non-negative")
        
        samples = processed_signal.filtered_samples
        
        if samples is None or len(samples) == 0:
            logger.debug("Empty samples, returning no peaks")
            return []
        
        try:
            # Calculate absolute values for peak detection
            abs_samples = np.abs(samples)
            
            # Find peaks using scipy's find_peaks
            # Peaks must exceed threshold and be separated by at least 50 samples
            peak_indices, properties = signal.find_peaks(
                abs_samples,
                height=threshold,
                distance=50  # Minimum distance between peaks
            )
            
            # Convert peak indices to Peak objects
            peaks = []
            for idx in peak_indices:
                amplitude = float(abs_samples[idx])
                
                # Estimate peak duration by finding where signal drops below threshold
                # Look forward and backward from peak
                start_idx = idx
                end_idx = idx
                
                # Search backward
                while start_idx > 0 and abs_samples[start_idx - 1] > threshold * 0.5:
                    start_idx -= 1
                
                # Search forward
                while end_idx < len(abs_samples) - 1 and abs_samples[end_idx + 1] > threshold * 0.5:
                    end_idx += 1
                
                # Calculate duration in milliseconds
                # Assuming sample rate from the original buffer
                duration_samples = end_idx - start_idx + 1
                duration_ms = int((duration_samples / 44100.0) * 1000)  # Default to 44.1kHz
                
                peak = Peak(
                    amplitude=amplitude,
                    timestamp=processed_signal.timestamp,
                    duration=duration_ms
                )
                peaks.append(peak)
            
            logger.debug(f"Detected {len(peaks)} peaks")
            return peaks
            
        except Exception as e:
            logger.error(f"Error detecting peaks: {e}")
            return []
