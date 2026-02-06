"""Unit tests for the KnockDetector component."""

import pytest
import numpy as np
from datetime import datetime, timedelta
from src.knock_detector import KnockDetector
from src.models import ProcessedSignal, Peak, KnockEvent
from src.exceptions import InvalidInputError


class TestKnockDetectorInitialization:
    """Tests for KnockDetector initialization."""
    
    def test_default_initialization(self):
        """Test KnockDetector initializes with default values."""
        detector = KnockDetector()
        assert detector.get_threshold() == 0.3
        assert detector.get_minimum_interval() == 50
    
    def test_custom_initialization(self):
        """Test KnockDetector initializes with custom values."""
        detector = KnockDetector(threshold=0.5, minimum_interval_ms=100)
        assert detector.get_threshold() == 0.5
        assert detector.get_minimum_interval() == 100
    
    def test_invalid_threshold_raises_error(self):
        """Test that invalid threshold raises InvalidInputError."""
        with pytest.raises(InvalidInputError, match="threshold must be between 0.0 and 1.0"):
            KnockDetector(threshold=-0.1)
        
        with pytest.raises(InvalidInputError, match="threshold must be between 0.0 and 1.0"):
            KnockDetector(threshold=1.5)
    
    def test_invalid_minimum_interval_raises_error(self):
        """Test that negative minimum interval raises InvalidInputError."""
        with pytest.raises(InvalidInputError, match="interval_ms must be non-negative"):
            KnockDetector(minimum_interval_ms=-10)


class TestKnockDetection:
    """Tests for knock detection functionality."""
    
    def test_detect_knock_above_threshold(self):
        """Test that knock is detected when energy exceeds threshold."""
        detector = KnockDetector(threshold=0.3)
        
        # Create signal with energy above threshold and valid peak
        signal = ProcessedSignal(
            energy=0.5,
            peaks=[Peak(amplitude=0.5, timestamp=datetime.now(), duration=20)],
            timestamp=datetime.now(),
            filtered_samples=np.array([0.1, 0.5, 0.2])
        )
        
        knock = detector.detect_knock(signal)
        
        assert knock is not None
        assert isinstance(knock, KnockEvent)
        assert knock.energy == 0.5
        assert 0.0 <= knock.confidence <= 1.0
    
    def test_no_detection_below_threshold(self):
        """Test that knock is not detected when energy is below threshold."""
        detector = KnockDetector(threshold=0.5)
        
        # Create signal with energy below threshold
        signal = ProcessedSignal(
            energy=0.3,
            peaks=[Peak(amplitude=0.3, timestamp=datetime.now(), duration=20)],
            timestamp=datetime.now(),
            filtered_samples=np.array([0.1, 0.3, 0.2])
        )
        
        knock = detector.detect_knock(signal)
        
        assert knock is None
    
    def test_no_detection_without_peaks(self):
        """Test that knock is not detected without peaks (no sharp attack)."""
        detector = KnockDetector(threshold=0.3)
        
        # Create signal with energy above threshold but no peaks
        signal = ProcessedSignal(
            energy=0.5,
            peaks=[],
            timestamp=datetime.now(),
            filtered_samples=np.array([0.1, 0.5, 0.2])
        )
        
        knock = detector.detect_knock(signal)
        
        assert knock is None
    
    def test_no_detection_with_long_duration_peak(self):
        """Test that knock is not detected with long duration peak."""
        detector = KnockDetector(threshold=0.3)
        
        # Create signal with long duration peak (not knock-like)
        signal = ProcessedSignal(
            energy=0.5,
            peaks=[Peak(amplitude=0.5, timestamp=datetime.now(), duration=100)],
            timestamp=datetime.now(),
            filtered_samples=np.array([0.1, 0.5, 0.2])
        )
        
        knock = detector.detect_knock(signal)
        
        assert knock is None


class TestDebouncing:
    """Tests for debouncing functionality."""
    
    def test_debouncing_prevents_double_counting(self):
        """Test that debouncing prevents detecting knocks within minimum interval."""
        detector = KnockDetector(threshold=0.3, minimum_interval_ms=50)
        
        timestamp1 = datetime.now()
        signal1 = ProcessedSignal(
            energy=0.5,
            peaks=[Peak(amplitude=0.5, timestamp=timestamp1, duration=20)],
            timestamp=timestamp1,
            filtered_samples=np.array([0.1, 0.5, 0.2])
        )
        
        # First knock should be detected
        knock1 = detector.detect_knock(signal1)
        assert knock1 is not None
        
        # Second knock within 50ms should not be detected
        timestamp2 = timestamp1 + timedelta(milliseconds=30)
        signal2 = ProcessedSignal(
            energy=0.5,
            peaks=[Peak(amplitude=0.5, timestamp=timestamp2, duration=20)],
            timestamp=timestamp2,
            filtered_samples=np.array([0.1, 0.5, 0.2])
        )
        
        knock2 = detector.detect_knock(signal2)
        assert knock2 is None
    
    def test_detection_after_minimum_interval(self):
        """Test that knock is detected after minimum interval has passed."""
        detector = KnockDetector(threshold=0.3, minimum_interval_ms=50)
        
        timestamp1 = datetime.now()
        signal1 = ProcessedSignal(
            energy=0.5,
            peaks=[Peak(amplitude=0.5, timestamp=timestamp1, duration=20)],
            timestamp=timestamp1,
            filtered_samples=np.array([0.1, 0.5, 0.2])
        )
        
        # First knock should be detected
        knock1 = detector.detect_knock(signal1)
        assert knock1 is not None
        
        # Second knock after 50ms should be detected
        timestamp2 = timestamp1 + timedelta(milliseconds=51)
        signal2 = ProcessedSignal(
            energy=0.5,
            peaks=[Peak(amplitude=0.5, timestamp=timestamp2, duration=20)],
            timestamp=timestamp2,
            filtered_samples=np.array([0.1, 0.5, 0.2])
        )
        
        knock2 = detector.detect_knock(signal2)
        assert knock2 is not None
    
    def test_reset_clears_debouncing(self):
        """Test that reset clears last knock timestamp."""
        detector = KnockDetector(threshold=0.3, minimum_interval_ms=50)
        
        timestamp1 = datetime.now()
        signal1 = ProcessedSignal(
            energy=0.5,
            peaks=[Peak(amplitude=0.5, timestamp=timestamp1, duration=20)],
            timestamp=timestamp1,
            filtered_samples=np.array([0.1, 0.5, 0.2])
        )
        
        # First knock should be detected
        knock1 = detector.detect_knock(signal1)
        assert knock1 is not None
        
        # Reset detector
        detector.reset()
        
        # Second knock immediately after reset should be detected
        timestamp2 = timestamp1 + timedelta(milliseconds=10)
        signal2 = ProcessedSignal(
            energy=0.5,
            peaks=[Peak(amplitude=0.5, timestamp=timestamp2, duration=20)],
            timestamp=timestamp2,
            filtered_samples=np.array([0.1, 0.5, 0.2])
        )
        
        knock2 = detector.detect_knock(signal2)
        assert knock2 is not None


class TestThresholdManagement:
    """Tests for threshold getter and setter."""
    
    def test_set_threshold(self):
        """Test setting threshold updates the value."""
        detector = KnockDetector(threshold=0.3)
        
        detector.set_threshold(0.7)
        
        assert detector.get_threshold() == 0.7
    
    def test_set_invalid_threshold_raises_error(self):
        """Test that setting invalid threshold raises InvalidInputError."""
        detector = KnockDetector()
        
        with pytest.raises(InvalidInputError, match="threshold must be between 0.0 and 1.0"):
            detector.set_threshold(-0.1)
        
        with pytest.raises(InvalidInputError, match="threshold must be between 0.0 and 1.0"):
            detector.set_threshold(1.5)
    
    def test_threshold_affects_detection(self):
        """Test that changing threshold affects detection behavior."""
        detector = KnockDetector(threshold=0.3)
        
        signal = ProcessedSignal(
            energy=0.5,
            peaks=[Peak(amplitude=0.5, timestamp=datetime.now(), duration=20)],
            timestamp=datetime.now(),
            filtered_samples=np.array([0.1, 0.5, 0.2])
        )
        
        # Should detect with threshold 0.3
        knock1 = detector.detect_knock(signal)
        assert knock1 is not None
        
        # Reset to allow immediate detection
        detector.reset()
        
        # Should not detect with threshold 0.7
        detector.set_threshold(0.7)
        knock2 = detector.detect_knock(signal)
        assert knock2 is None


class TestMinimumIntervalManagement:
    """Tests for minimum interval getter and setter."""
    
    def test_set_minimum_interval(self):
        """Test setting minimum interval updates the value."""
        detector = KnockDetector(minimum_interval_ms=50)
        
        detector.set_minimum_interval(100)
        
        assert detector.get_minimum_interval() == 100
    
    def test_set_invalid_minimum_interval_raises_error(self):
        """Test that setting negative minimum interval raises InvalidInputError."""
        detector = KnockDetector()
        
        with pytest.raises(InvalidInputError, match="interval_ms must be non-negative"):
            detector.set_minimum_interval(-10)
    
    def test_minimum_interval_affects_debouncing(self):
        """Test that changing minimum interval affects debouncing behavior."""
        detector = KnockDetector(threshold=0.3, minimum_interval_ms=50)
        
        timestamp1 = datetime.now()
        signal1 = ProcessedSignal(
            energy=0.5,
            peaks=[Peak(amplitude=0.5, timestamp=timestamp1, duration=20)],
            timestamp=timestamp1,
            filtered_samples=np.array([0.1, 0.5, 0.2])
        )
        
        # First knock
        knock1 = detector.detect_knock(signal1)
        assert knock1 is not None
        
        # Change minimum interval to 100ms
        detector.set_minimum_interval(100)
        
        # Second knock at 60ms should not be detected (now requires 100ms)
        timestamp2 = timestamp1 + timedelta(milliseconds=60)
        signal2 = ProcessedSignal(
            energy=0.5,
            peaks=[Peak(amplitude=0.5, timestamp=timestamp2, duration=20)],
            timestamp=timestamp2,
            filtered_samples=np.array([0.1, 0.5, 0.2])
        )
        
        knock2 = detector.detect_knock(signal2)
        assert knock2 is None


class TestConfidenceCalculation:
    """Tests for confidence calculation."""
    
    def test_confidence_increases_with_energy(self):
        """Test that confidence increases as energy exceeds threshold."""
        detector = KnockDetector(threshold=0.3)
        
        # Low energy knock
        signal1 = ProcessedSignal(
            energy=0.35,
            peaks=[Peak(amplitude=0.35, timestamp=datetime.now(), duration=20)],
            timestamp=datetime.now(),
            filtered_samples=np.array([0.1, 0.35, 0.2])
        )
        knock1 = detector.detect_knock(signal1)
        
        detector.reset()
        
        # High energy knock
        signal2 = ProcessedSignal(
            energy=0.8,
            peaks=[Peak(amplitude=0.8, timestamp=datetime.now(), duration=20)],
            timestamp=datetime.now(),
            filtered_samples=np.array([0.1, 0.8, 0.2])
        )
        knock2 = detector.detect_knock(signal2)
        
        assert knock1 is not None
        assert knock2 is not None
        assert knock2.confidence > knock1.confidence
    
    def test_confidence_bounded_to_one(self):
        """Test that confidence never exceeds 1.0."""
        detector = KnockDetector(threshold=0.1)
        
        # Very high energy knock
        signal = ProcessedSignal(
            energy=10.0,
            peaks=[Peak(amplitude=10.0, timestamp=datetime.now(), duration=20)],
            timestamp=datetime.now(),
            filtered_samples=np.array([0.1, 10.0, 0.2])
        )
        knock = detector.detect_knock(signal)
        
        assert knock is not None
        assert knock.confidence <= 1.0
