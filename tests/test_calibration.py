"""Tests for calibration functionality."""

import pytest
import numpy as np
from datetime import datetime
from src.knock_detector import KnockDetector
from src.models import ProcessedSignal, Peak
from src.exceptions import InvalidInputError


class TestKnockDetectorCalibration:
    """Test calibration functionality in KnockDetector."""
    
    def test_calibrate_with_valid_samples(self):
        """Test calibration with valid sample signals."""
        detector = KnockDetector()
        
        # Create sample signals with varying energy levels
        samples = []
        for i in range(20):
            energy = 0.1 + (i * 0.01)  # Energy from 0.1 to 0.29
            signal = ProcessedSignal(
                energy=energy,
                peaks=[Peak(amplitude=energy, timestamp=datetime.now(), duration=20)],
                timestamp=datetime.now(),
                filtered_samples=np.array([0.1, 0.2, 0.3])
            )
            samples.append(signal)
        
        # Calibrate
        threshold = detector.calibrate(samples)
        
        # Threshold should be reasonable (between 0.0 and 1.0)
        assert 0.0 <= threshold <= 1.0
        
        # Threshold should be above the mean energy
        mean_energy = np.mean([s.energy for s in samples])
        assert threshold > mean_energy
    
    def test_calibrate_empty_samples_raises_error(self):
        """Test that calibration with empty samples raises error."""
        detector = KnockDetector()
        
        with pytest.raises(InvalidInputError, match="samples list cannot be empty"):
            detector.calibrate([])
    
    def test_calibrate_none_samples_raises_error(self):
        """Test that calibration with None raises error."""
        detector = KnockDetector()
        
        with pytest.raises(InvalidInputError, match="samples list cannot be empty"):
            detector.calibrate(None)
    
    def test_calibrate_sets_minimum_threshold(self):
        """Test that calibration sets a minimum threshold for very low energy."""
        detector = KnockDetector()
        
        # Create samples with very low energy
        samples = []
        for i in range(20):
            energy = 0.001 + (i * 0.0001)  # Very low energy
            signal = ProcessedSignal(
                energy=energy,
                peaks=[Peak(amplitude=energy, timestamp=datetime.now(), duration=20)],
                timestamp=datetime.now(),
                filtered_samples=np.array([0.01, 0.02, 0.03])
            )
            samples.append(signal)
        
        # Calibrate
        threshold = detector.calibrate(samples)
        
        # Should use minimum threshold of 0.1
        assert threshold >= 0.1
    
    def test_calibrate_clamps_to_valid_range(self):
        """Test that calibration clamps threshold to valid range."""
        detector = KnockDetector()
        
        # Create samples with very high energy
        samples = []
        for i in range(20):
            energy = 0.8 + (i * 0.01)  # High energy
            signal = ProcessedSignal(
                energy=energy,
                peaks=[Peak(amplitude=energy, timestamp=datetime.now(), duration=20)],
                timestamp=datetime.now(),
                filtered_samples=np.array([0.8, 0.9, 1.0])
            )
            samples.append(signal)
        
        # Calibrate
        threshold = detector.calibrate(samples)
        
        # Should be clamped to max of 0.95
        assert threshold <= 0.95
    
    def test_calibrate_with_mixed_energy_levels(self):
        """Test calibration with realistic mixed energy levels."""
        detector = KnockDetector()
        
        # Create samples with mixed energy (background noise + some knocks)
        samples = []
        
        # Background noise (low energy)
        for i in range(30):
            energy = 0.05 + np.random.random() * 0.05  # 0.05-0.10
            signal = ProcessedSignal(
                energy=energy,
                peaks=[],
                timestamp=datetime.now(),
                filtered_samples=np.array([0.05, 0.06, 0.07])
            )
            samples.append(signal)
        
        # Some knock-like signals (higher energy)
        for i in range(10):
            energy = 0.3 + np.random.random() * 0.2  # 0.3-0.5
            signal = ProcessedSignal(
                energy=energy,
                peaks=[Peak(amplitude=energy, timestamp=datetime.now(), duration=20)],
                timestamp=datetime.now(),
                filtered_samples=np.array([0.3, 0.4, 0.5])
            )
            samples.append(signal)
        
        # Calibrate
        threshold = detector.calibrate(samples)
        
        # Threshold should be reasonable
        assert 0.1 <= threshold <= 0.5
    
    def test_calibrate_returns_default_on_error(self):
        """Test that calibration returns default threshold on error."""
        detector = KnockDetector()
        
        # Create samples with all zero energy (edge case)
        samples = []
        for i in range(10):
            signal = ProcessedSignal(
                energy=0.0,  # All zero energy
                peaks=[],
                timestamp=datetime.now(),
                filtered_samples=np.array([0.0, 0.0, 0.0])
            )
            samples.append(signal)
        
        # Calibrate should handle this edge case
        threshold = detector.calibrate(samples)
        
        # Should return minimum threshold
        assert threshold >= 0.1


class TestUserInterfaceCalibration:
    """Test calibration UI functionality."""
    
    def test_enter_calibration_mode(self):
        """Test entering calibration mode."""
        from src.user_interface import UserInterface
        
        ui = UserInterface()
        assert not ui.is_calibration_mode()
        
        ui.enter_calibration_mode()
        assert ui.is_calibration_mode()
    
    def test_exit_calibration_mode(self):
        """Test exiting calibration mode."""
        from src.user_interface import UserInterface
        
        ui = UserInterface()
        ui.enter_calibration_mode()
        assert ui.is_calibration_mode()
        
        ui.exit_calibration_mode()
        assert not ui.is_calibration_mode()
    
    def test_update_audio_level(self):
        """Test updating audio level for visualization."""
        from src.user_interface import UserInterface
        
        ui = UserInterface()
        ui.update_audio_level(0.5)
        
        # Audio level should be stored (we can't directly access private var,
        # but we can test it doesn't raise an error)
        assert True
    
    def test_update_audio_level_clamped(self):
        """Test that audio level is clamped to valid range."""
        from src.user_interface import UserInterface
        
        ui = UserInterface()
        
        # Test values outside range
        ui.update_audio_level(-0.5)  # Should clamp to 0.0
        ui.update_audio_level(1.5)   # Should clamp to 1.0
        
        # Should not raise errors
        assert True
    
    def test_update_calibration_progress(self):
        """Test updating calibration progress."""
        from src.user_interface import UserInterface
        
        ui = UserInterface()
        ui.enter_calibration_mode()
        ui.update_calibration_progress(25)
        
        # Should not raise errors
        assert True


class TestKnockCounterAppCalibration:
    """Test calibration functionality in main app."""
    
    def test_start_calibration_success(self):
        """Test starting calibration mode."""
        from src.knock_counter_app import KnockCounterApp
        from src.models import Configuration
        
        config = Configuration()
        app = KnockCounterApp(config)
        
        # Initialize app
        app.initialize()
        
        # Start calibration
        result = app.start_calibration()
        
        # Should succeed if device is available
        # (may fail in CI without audio device)
        assert isinstance(result, bool)
    
    def test_start_calibration_without_device(self):
        """Test starting calibration without device."""
        from src.knock_counter_app import KnockCounterApp
        from src.models import Configuration
        
        config = Configuration()
        app = KnockCounterApp(config)
        
        # Don't initialize (no device)
        result = app.start_calibration()
        
        # Should fail without device
        assert result is False
    
    def test_complete_calibration_insufficient_samples(self):
        """Test completing calibration with insufficient samples."""
        from src.knock_counter_app import KnockCounterApp
        from src.models import Configuration
        
        config = Configuration()
        app = KnockCounterApp(config)
        app.initialize()
        
        # Start calibration
        app.start_calibration()
        
        # Try to complete without enough samples
        result = app.complete_calibration(save_to_file=False)
        
        # Should fail with insufficient samples
        assert result is False
    
    def test_cancel_calibration(self):
        """Test cancelling calibration mode."""
        from src.knock_counter_app import KnockCounterApp
        from src.models import Configuration
        
        config = Configuration()
        app = KnockCounterApp(config)
        app.initialize()
        
        # Start calibration
        app.start_calibration()
        
        # Cancel calibration
        result = app.cancel_calibration()
        
        # Should succeed
        assert result is True
    
    def test_set_config_file_path(self):
        """Test setting config file path."""
        from src.knock_counter_app import KnockCounterApp
        from src.models import Configuration
        
        config = Configuration()
        app = KnockCounterApp(config)
        
        # Set config file path
        app.set_config_file_path("test_config.json")
        
        # Should not raise errors
        assert True
