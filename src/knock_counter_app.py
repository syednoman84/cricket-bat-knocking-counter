"""Main application orchestrator for the Knock Counter."""

import logging
import time
import threading
from typing import Optional, List
from datetime import datetime

from src.audio_capture import AudioCapture
from src.signal_processor import SignalProcessor
from src.knock_detector import KnockDetector
from src.count_manager import CountManager
from src.user_interface import UserInterface
from src.models import Configuration, SessionStatus, ProcessedSignal
from src.exceptions import (
    AudioDeviceDisconnectedError,
    AudioDeviceNotFoundError,
    AudioPermissionError,
    AudioConfigurationError,
    KnockCounterError
)
from config.config_loader import save_config_file

# Configure logger for this module
logger = logging.getLogger(__name__)


class KnockCounterApp:
    """Main application that coordinates all components.
    
    This class wires together the audio capture, signal processing, knock detection,
    count management, and user interface components into a cohesive application.
    It implements the main event loop for real-time audio processing.
    """
    
    def __init__(self, config: Optional[Configuration] = None):
        """Initialize the Knock Counter application.
        
        Args:
            config: Configuration parameters (uses defaults if None)
        """
        self._config = config or Configuration()
        self._running = False
        self._shutdown_requested = False
        self._calibration_mode = False
        self._calibration_samples: List[ProcessedSignal] = []
        self._config_file_path = "config.json"
        
        # Initialize components
        logger.info("Initializing Knock Counter application")
        self._audio_capture = AudioCapture()
        self._signal_processor = SignalProcessor(
            high_pass_cutoff=self._config.high_pass_cutoff
        )
        self._knock_detector = KnockDetector(
            threshold=self._config.detection_threshold,
            minimum_interval_ms=self._config.minimum_interval
        )
        self._count_manager = CountManager()
        self._ui = UserInterface()
        
        # Track device connection state
        self._device_connected = False
        
        logger.info("Knock Counter application initialized")
    
    def initialize(self) -> bool:
        """Initialize the application and audio capture.
        
        Returns:
            True if initialization successful, False otherwise
        """
        try:
            logger.info("Initializing audio capture")
            self._audio_capture.initialize(
                sample_rate=self._config.sample_rate,
                buffer_size=self._config.buffer_size
            )
            self._device_connected = True
            self._ui.update_device_status(True)
            logger.info("Application initialized successfully")
            return True
            
        except AudioDeviceNotFoundError as e:
            logger.error(f"Audio device not found: {e}")
            self._ui.display_error(str(e))
            self._device_connected = False
            self._ui.update_device_status(False)
            return False
            
        except AudioPermissionError as e:
            logger.error(f"Microphone permission denied: {e}")
            self._ui.display_error(str(e))
            self._device_connected = False
            self._ui.update_device_status(False)
            return False
            
        except AudioConfigurationError as e:
            logger.error(f"Audio configuration error: {e}")
            self._ui.display_error(str(e))
            return False
            
        except Exception as e:
            logger.error(f"Unexpected error during initialization: {e}")
            self._ui.display_error(f"Initialization failed: {e}")
            return False
    
    def start_session(self) -> bool:
        """Start a new counting session.
        
        Returns:
            True if session started successfully, False otherwise
        """
        try:
            # Ensure device is connected
            if not self._device_connected:
                logger.warning("Cannot start session: device not connected")
                self._ui.display_error("Cannot start: microphone not connected")
                return False
            
            # Start count manager session
            self._count_manager.start_session()
            
            # Start audio capture
            self._audio_capture.start()
            
            # Reset knock detector state
            self._knock_detector.reset()
            
            # Update UI
            self._ui.update_session_state(self._count_manager.get_session_state())
            self._ui.clear_error()
            
            logger.info("Session started")
            return True
            
        except RuntimeError as e:
            logger.error(f"Failed to start session: {e}")
            self._ui.display_error(str(e))
            return False
        except Exception as e:
            logger.error(f"Unexpected error starting session: {e}")
            self._ui.display_error(f"Failed to start session: {e}")
            return False
    
    def stop_session(self) -> bool:
        """Stop the current session, preserving the count.
        
        Returns:
            True if session stopped successfully, False otherwise
        """
        try:
            # Stop count manager session
            self._count_manager.stop_session()
            
            # Stop audio capture
            self._audio_capture.stop()
            
            # Update UI
            self._ui.update_session_state(self._count_manager.get_session_state())
            
            logger.info("Session stopped")
            return True
            
        except RuntimeError as e:
            logger.error(f"Failed to stop session: {e}")
            self._ui.display_error(str(e))
            return False
        except Exception as e:
            logger.error(f"Unexpected error stopping session: {e}")
            self._ui.display_error(f"Failed to stop session: {e}")
            return False
    
    def resume_session(self) -> bool:
        """Resume a paused session.
        
        Returns:
            True if session resumed successfully, False otherwise
        """
        try:
            # Ensure device is connected
            if not self._device_connected:
                logger.warning("Cannot resume session: device not connected")
                self._ui.display_error("Cannot resume: microphone not connected")
                return False
            
            # Resume count manager session
            self._count_manager.resume_session()
            
            # Restart audio capture
            self._audio_capture.start()
            
            # Update UI
            self._ui.update_session_state(self._count_manager.get_session_state())
            self._ui.clear_error()
            
            logger.info("Session resumed")
            return True
            
        except RuntimeError as e:
            logger.error(f"Failed to resume session: {e}")
            self._ui.display_error(str(e))
            return False
        except Exception as e:
            logger.error(f"Unexpected error resuming session: {e}")
            self._ui.display_error(f"Failed to resume session: {e}")
            return False
    
    def reset_session(self) -> bool:
        """Reset the count and return to idle state.
        
        Returns:
            True if reset successful, False otherwise
        """
        try:
            # Stop audio capture if running
            if self._count_manager.get_session_state().status == SessionStatus.RUNNING:
                self._audio_capture.stop()
            
            # Reset count manager
            self._count_manager.reset_count()
            
            # Reset knock detector
            self._knock_detector.reset()
            
            # Update UI
            self._ui.update_session_state(self._count_manager.get_session_state())
            self._ui.clear_error()
            
            logger.info("Session reset")
            return True
            
        except Exception as e:
            logger.error(f"Unexpected error resetting session: {e}")
            self._ui.display_error(f"Failed to reset session: {e}")
            return False
    
    def adjust_threshold(self, delta: float) -> None:
        """Adjust the detection threshold.
        
        Args:
            delta: Amount to adjust threshold by (positive or negative)
        """
        try:
            current = self._knock_detector.get_threshold()
            new_threshold = max(0.0, min(1.0, current + delta))
            
            self._knock_detector.set_threshold(new_threshold)
            self._ui.set_threshold_value(new_threshold)
            
            logger.info(f"Threshold adjusted to {new_threshold:.2f}")
            
        except Exception as e:
            logger.error(f"Error adjusting threshold: {e}")
            self._ui.display_error(f"Failed to adjust threshold: {e}")
    
    def start_calibration(self) -> bool:
        """Start calibration mode.
        
        Returns:
            True if calibration started successfully, False otherwise
        """
        try:
            # Ensure device is connected
            if not self._device_connected:
                logger.warning("Cannot start calibration: device not connected")
                self._ui.display_error("Cannot calibrate: microphone not connected")
                return False
            
            # Stop any active session
            if self._count_manager.get_session_state().status == SessionStatus.RUNNING:
                self.stop_session()
            
            # Enter calibration mode
            self._calibration_mode = True
            self._calibration_samples = []
            self._ui.enter_calibration_mode()
            
            # Start audio capture for calibration
            self._audio_capture.start()
            
            logger.info("Calibration mode started")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start calibration: {e}")
            self._ui.display_error(f"Failed to start calibration: {e}")
            return False
    
    def complete_calibration(self, save_to_file: bool = True) -> bool:
        """Complete calibration and apply the calibrated threshold.
        
        Args:
            save_to_file: Whether to save the calibrated threshold to config file
            
        Returns:
            True if calibration completed successfully, False otherwise
        """
        try:
            if not self._calibration_mode:
                logger.warning("Not in calibration mode")
                return False
            
            if len(self._calibration_samples) < 10:
                logger.warning(f"Insufficient calibration samples: {len(self._calibration_samples)}")
                self._ui.display_error("Insufficient samples for calibration. Collect more data.")
                return False
            
            # Calibrate using collected samples
            calibrated_threshold = self._knock_detector.calibrate(self._calibration_samples)
            
            # Apply the calibrated threshold
            self._knock_detector.set_threshold(calibrated_threshold)
            self._ui.set_threshold_value(calibrated_threshold)
            
            # Save to configuration file if requested
            if save_to_file:
                try:
                    config_dict = {
                        'sample_rate': self._config.sample_rate,
                        'buffer_size': self._config.buffer_size,
                        'detection_threshold': calibrated_threshold,
                        'minimum_interval': self._config.minimum_interval,
                        'high_pass_cutoff': self._config.high_pass_cutoff
                    }
                    save_config_file(config_dict, self._config_file_path)
                    logger.info(f"Saved calibrated threshold to {self._config_file_path}")
                except Exception as save_error:
                    logger.warning(f"Failed to save config file: {save_error}")
                    # Don't fail calibration if save fails
            
            # Exit calibration mode
            self._calibration_mode = False
            self._calibration_samples = []
            self._ui.exit_calibration_mode()
            
            # Stop audio capture
            self._audio_capture.stop()
            
            logger.info(f"Calibration completed: threshold={calibrated_threshold:.4f}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to complete calibration: {e}")
            self._ui.display_error(f"Calibration failed: {e}")
            return False
    
    def cancel_calibration(self) -> bool:
        """Cancel calibration mode without applying changes.
        
        Returns:
            True if calibration cancelled successfully, False otherwise
        """
        try:
            if not self._calibration_mode:
                logger.warning("Not in calibration mode")
                return False
            
            # Exit calibration mode
            self._calibration_mode = False
            self._calibration_samples = []
            self._ui.exit_calibration_mode()
            
            # Stop audio capture
            self._audio_capture.stop()
            
            logger.info("Calibration cancelled")
            return True
            
        except Exception as e:
            logger.error(f"Failed to cancel calibration: {e}")
            return False
    
    def set_config_file_path(self, path: str) -> None:
        """Set the configuration file path for saving calibrated settings.
        
        Args:
            path: Path to configuration file
        """
        self._config_file_path = path
    
    def process_audio_loop(self) -> None:
        """Main audio processing loop.
        
        This method runs continuously while the session is active, processing
        audio buffers through the detection pipeline.
        """
        logger.info("Starting audio processing loop")
        
        while self._running and not self._shutdown_requested:
            try:
                # Handle calibration mode
                if self._calibration_mode:
                    # Get next audio buffer
                    audio_buffer = self._audio_capture.get_next_buffer()
                    
                    # Process through signal processor
                    processed_signal = self._signal_processor.process_buffer(audio_buffer)
                    
                    # Store sample for calibration
                    self._calibration_samples.append(processed_signal)
                    
                    # Update UI with audio level
                    self._ui.update_audio_level(processed_signal.energy)
                    self._ui.update_calibration_progress(len(self._calibration_samples))
                    
                    # Continue to next iteration
                    time.sleep(0.01)
                    continue
                
                # Check if session is running
                session_state = self._count_manager.get_session_state()
                if session_state.status != SessionStatus.RUNNING:
                    # Not running, just update UI and sleep
                    time.sleep(0.1)
                    continue
                
                # Get next audio buffer
                audio_buffer = self._audio_capture.get_next_buffer()
                
                # Process through signal processor
                processed_signal = self._signal_processor.process_buffer(audio_buffer)
                
                # Detect knock
                knock_event = self._knock_detector.detect_knock(processed_signal)
                
                # If knock detected, increment count
                if knock_event is not None:
                    new_count = self._count_manager.increment_count()
                    self._ui.update_count(new_count)
                    self._ui.show_knock_feedback()
                    logger.info(f"Knock detected! Count: {new_count}")
                
                # Update UI with current session state
                self._ui.update_session_state(self._count_manager.get_session_state())
                
            except AudioDeviceDisconnectedError as e:
                logger.error(f"Audio device disconnected: {e}")
                self._device_connected = False
                self._ui.update_device_status(False)
                self._ui.display_error("Microphone disconnected. Reconnect and resume.")
                
                # Stop the session but preserve count
                try:
                    if self._count_manager.get_session_state().status == SessionStatus.RUNNING:
                        self._count_manager.stop_session()
                        self._ui.update_session_state(self._count_manager.get_session_state())
                except:
                    pass
                
                # Wait for reconnection
                time.sleep(1.0)
                
                # Try to reconnect
                try:
                    if self._audio_capture.is_device_available():
                        logger.info("Device available again, attempting reconnection")
                        self._audio_capture.initialize(
                            sample_rate=self._config.sample_rate,
                            buffer_size=self._config.buffer_size
                        )
                        self._device_connected = True
                        self._ui.update_device_status(True)
                        self._ui.display_error("Device reconnected. Press 'P' to resume.")
                except Exception as reconnect_error:
                    logger.error(f"Reconnection failed: {reconnect_error}")
                
            except KnockCounterError as e:
                # Log error but continue processing
                logger.error(f"Processing error: {e}")
                # Don't update UI error for every processing error to avoid spam
                time.sleep(0.01)
                
            except Exception as e:
                # Unexpected error - log and continue
                logger.error(f"Unexpected error in processing loop: {e}", exc_info=True)
                time.sleep(0.01)
        
        logger.info("Audio processing loop stopped")
    
    def run(self) -> None:
        """Run the main application.
        
        This method starts the processing loop and keeps the application running
        until shutdown is requested.
        """
        logger.info("Starting Knock Counter application")
        self._running = True
        
        # Update initial UI state
        self._ui.update_session_state(self._count_manager.get_session_state())
        self._ui.update_device_status(self._device_connected)
        self._ui.set_threshold_value(self._knock_detector.get_threshold())
        
        # Start processing loop in main thread
        # (UI will be handled separately by the caller)
        self.process_audio_loop()
        
        logger.info("Knock Counter application stopped")
    
    def shutdown(self) -> None:
        """Gracefully shutdown the application.
        
        Stops all processing, closes audio streams, and releases resources.
        """
        logger.info("Shutting down Knock Counter application")
        self._shutdown_requested = True
        self._running = False
        
        # Stop audio capture
        try:
            self._audio_capture.stop()
        except Exception as e:
            logger.error(f"Error stopping audio capture: {e}")
        
        # Stop session if running
        try:
            session_state = self._count_manager.get_session_state()
            if session_state.status == SessionStatus.RUNNING:
                self._count_manager.stop_session()
        except Exception as e:
            logger.error(f"Error stopping session: {e}")
        
        logger.info("Shutdown complete")
    
    def get_ui(self) -> UserInterface:
        """Get the user interface component.
        
        Returns:
            The UserInterface instance
        """
        return self._ui
    
    def get_count_manager(self) -> CountManager:
        """Get the count manager component.
        
        Returns:
            The CountManager instance
        """
        return self._count_manager
    
    def get_knock_detector(self) -> KnockDetector:
        """Get the knock detector component.
        
        Returns:
            The KnockDetector instance
        """
        return self._knock_detector
    
    def is_running(self) -> bool:
        """Check if the application is running.
        
        Returns:
            True if running, False otherwise
        """
        return self._running
