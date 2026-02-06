"""Unit tests for SignalProcessor component."""

import pytest
import numpy as np
from datetime import datetime
from src.signal_processor import SignalProcessor
from src.models import AudioBuffer, ProcessedSignal, Peak


class TestSignalProcessor:
    """Test suite for SignalProcessor class."""
    
    def test_initialization(self):
        """Test SignalProcessor initialization with default parameters."""
        processor = SignalProcessor()
        assert processor is not None
        assert processor._high_pass_cutoff == 80.0
    
    def test_initialization_custom_cutoff(self):
        """Test SignalProcessor initialization with custom cutoff."""
        processor = SignalProcessor(high_pass_cutoff=100.0)
        assert processor._high_pass_cutoff == 100.0
    
    def test_calculate_energy_empty_buffer(self):
        """Test energy calculation on empty buffer."""
        processor = SignalProcessor()
        buffer = AudioBuffer(
            samples=np.array([]),
            sample_rate=44100,
            timestamp=datetime.now(),
            channel_count=1
        )
        energy = processor.calculate_energy(buffer)
        assert energy == 0.0
    
    def test_calculate_energy_zero_signal(self):
        """Test energy calculation on zero signal."""
        processor = SignalProcessor()
        buffer = AudioBuffer(
            samples=np.zeros(1024),
            sample_rate=44100,
            timestamp=datetime.now(),
            channel_count=1
        )
        energy = processor.calculate_energy(buffer)
        assert energy == 0.0
    
    def test_calculate_energy_known_signal(self):
        """Test energy calculation on known signal."""
        processor = SignalProcessor()
        # Create a signal with known RMS value
        # For a sine wave with amplitude A, RMS = A / sqrt(2)
        amplitude = 1.0
        samples = amplitude * np.sin(2 * np.pi * 440 * np.arange(1024) / 44100)
        buffer = AudioBuffer(
            samples=samples,
            sample_rate=44100,
            timestamp=datetime.now(),
            channel_count=1
        )
        energy = processor.calculate_energy(buffer)
        expected_rms = amplitude / np.sqrt(2)
        assert abs(energy - expected_rms) < 0.01
    
    def test_apply_high_pass_filter_empty_buffer(self):
        """Test high-pass filter on empty buffer."""
        processor = SignalProcessor()
        buffer = AudioBuffer(
            samples=np.array([]),
            sample_rate=44100,
            timestamp=datetime.now(),
            channel_count=1
        )
        filtered = processor.apply_high_pass_filter(buffer, 80.0)
        assert len(filtered) == 0
    
    def test_apply_high_pass_filter_removes_low_frequencies(self):
        """Test that high-pass filter attenuates low frequencies."""
        processor = SignalProcessor()
        
        # Create a signal with low frequency (50 Hz) and high frequency (1000 Hz)
        sample_rate = 44100
        duration = 1.0
        t = np.arange(int(sample_rate * duration)) / sample_rate
        
        low_freq_signal = np.sin(2 * np.pi * 50 * t)
        high_freq_signal = np.sin(2 * np.pi * 1000 * t)
        combined_signal = low_freq_signal + high_freq_signal
        
        buffer = AudioBuffer(
            samples=combined_signal,
            sample_rate=sample_rate,
            timestamp=datetime.now(),
            channel_count=1
        )
        
        # Apply high-pass filter with 80 Hz cutoff
        filtered = processor.apply_high_pass_filter(buffer, 80.0)
        
        # The filtered signal should have less low-frequency content
        # Calculate energy in low frequency band
        original_low_energy = np.sum(low_freq_signal ** 2)
        filtered_energy = np.sum(filtered ** 2)
        
        # Filtered signal should have less total energy (low freq removed)
        assert filtered_energy < np.sum(combined_signal ** 2)
    
    def test_apply_high_pass_filter_cutoff_above_nyquist(self):
        """Test high-pass filter with cutoff above Nyquist frequency."""
        processor = SignalProcessor()
        samples = np.random.randn(1024)
        buffer = AudioBuffer(
            samples=samples,
            sample_rate=44100,
            timestamp=datetime.now(),
            channel_count=1
        )
        
        # Cutoff above Nyquist (22050 Hz)
        filtered = processor.apply_high_pass_filter(buffer, 30000.0)
        
        # Should return original samples
        np.testing.assert_array_almost_equal(filtered, samples)
    
    def test_detect_peaks_empty_signal(self):
        """Test peak detection on empty signal."""
        processor = SignalProcessor()
        signal = ProcessedSignal(
            energy=0.0,
            peaks=[],
            timestamp=datetime.now(),
            filtered_samples=np.array([])
        )
        peaks = processor.detect_peaks(signal, threshold=0.1)
        assert len(peaks) == 0
    
    def test_detect_peaks_below_threshold(self):
        """Test peak detection with signal below threshold."""
        processor = SignalProcessor()
        # Create low-amplitude signal
        samples = 0.01 * np.sin(2 * np.pi * 440 * np.arange(1024) / 44100)
        signal = ProcessedSignal(
            energy=0.01,
            peaks=[],
            timestamp=datetime.now(),
            filtered_samples=samples
        )
        peaks = processor.detect_peaks(signal, threshold=0.5)
        assert len(peaks) == 0
    
    def test_detect_peaks_with_synthetic_peaks(self):
        """Test peak detection with synthetic peaks."""
        processor = SignalProcessor()
        
        # Create signal with clear peaks
        samples = np.zeros(1024)
        samples[100] = 1.0  # Peak 1
        samples[500] = 0.8  # Peak 2
        
        signal = ProcessedSignal(
            energy=0.5,
            peaks=[],
            timestamp=datetime.now(),
            filtered_samples=samples
        )
        
        peaks = processor.detect_peaks(signal, threshold=0.5)
        
        # Should detect both peaks
        assert len(peaks) == 2
        assert all(isinstance(p, Peak) for p in peaks)
        assert all(p.amplitude >= 0.5 for p in peaks)
    
    def test_process_buffer_complete_pipeline(self):
        """Test complete processing pipeline."""
        processor = SignalProcessor()
        
        # Create a buffer with mixed frequencies
        sample_rate = 44100
        duration = 0.1
        t = np.arange(int(sample_rate * duration)) / sample_rate
        samples = np.sin(2 * np.pi * 50 * t) + 2 * np.sin(2 * np.pi * 1000 * t)
        
        buffer = AudioBuffer(
            samples=samples,
            sample_rate=sample_rate,
            timestamp=datetime.now(),
            channel_count=1
        )
        
        result = processor.process_buffer(buffer)
        
        # Verify result structure
        assert isinstance(result, ProcessedSignal)
        assert result.energy >= 0
        assert isinstance(result.peaks, list)
        assert len(result.filtered_samples) == len(samples)
        assert result.timestamp is not None
    
    def test_process_buffer_preserves_sample_count(self):
        """Test that processing preserves sample count."""
        processor = SignalProcessor()
        
        samples = np.random.randn(2048)
        buffer = AudioBuffer(
            samples=samples,
            sample_rate=44100,
            timestamp=datetime.now(),
            channel_count=1
        )
        
        result = processor.process_buffer(buffer)
        
        assert len(result.filtered_samples) == len(samples)
