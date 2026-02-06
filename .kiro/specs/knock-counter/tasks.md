# Implementation Plan: Knock Counter

## Overview

This implementation plan breaks down the knock counter application into discrete, incremental coding tasks. The application will be built using Python with PyAudio for audio capture, NumPy/SciPy for signal processing, and Hypothesis for property-based testing. The implementation follows a bottom-up approach, building core components first and integrating them progressively.

## Tasks

- [x] 1. Set up project structure and dependencies
  - Create project directory structure (src/, tests/, config/)
  - Create requirements.txt with dependencies: pyaudio, numpy, scipy, hypothesis, pytest
  - Create setup.py or pyproject.toml for package configuration
  - Set up pytest configuration for running tests
  - Create __init__.py files for Python packages
  - _Requirements: All (foundational)_

- [x] 2. Implement core data models
  - [x] 2.1 Create data model classes
    - Implement AudioBuffer class with samples, sample_rate, timestamp, channel_count
    - Implement ProcessedSignal class with energy, peaks, timestamp, filtered_samples
    - Implement Peak class with amplitude, timestamp, duration
    - Implement KnockEvent class with timestamp, confidence, energy
    - Implement SessionState class with status enum, count, start_time, total_duration
    - Implement Configuration class with all audio and detection parameters
    - _Requirements: 1.4, 1.5, 2.5, 3.1, 5.1, 6.1_
  
  - [ ]* 2.2 Write property test for data model immutability
    - **Property: Data model round-trip consistency**
    - **Validates: Requirements 3.2**
    - Generate random data model instances, verify serialization/deserialization preserves values

- [x] 3. Implement Audio Capture component
  - [x] 3.1 Create AudioCapture class with PyAudio integration
    - Implement initialize() method with sample rate and buffer size parameters
    - Implement start() method to begin audio stream
    - Implement stop() method to close audio stream
    - Implement get_next_buffer() method to retrieve audio data
    - Implement is_device_available() to check microphone status
    - Implement get_supported_sample_rates() to query device capabilities
    - Handle PyAudio exceptions and convert to custom error types
    - _Requirements: 1.1, 1.2, 1.3, 1.5_
  
  - [ ]* 3.2 Write property test for sample rate support
    - **Property 1: Sample Rate Support**
    - **Validates: Requirements 1.5**
    - Generate random sample rates between 16000-48000, verify initialization succeeds
  
  - [ ]* 3.3 Write unit tests for audio capture edge cases
    - Test device unavailable scenario
    - Test device disconnection during capture
    - Test invalid sample rate handling
    - Test buffer overflow handling
    - _Requirements: 1.3, 7.2_

- [x] 4. Checkpoint - Verify audio capture works
  - Ensure all tests pass, ask the user if questions arise.

- [x] 5. Implement Signal Processor component
  - [x] 5.1 Create SignalProcessor class with filtering and analysis
    - Implement process_buffer() method to process AudioBuffer
    - Implement calculate_energy() using RMS calculation over sliding windows
    - Implement apply_high_pass_filter() using scipy.signal with 80Hz cutoff
    - Implement detect_peaks() to identify energy peaks in signal
    - Use numpy for efficient array operations
    - _Requirements: 2.1, 2.2_
  
  - [ ]* 5.2 Write property test for audio buffer integrity
    - **Property 2: Audio Buffer Integrity**
    - **Validates: Requirements 1.4**
    - Generate random audio buffer sequences, verify all samples preserved in order
  
  - [ ]* 5.3 Write unit tests for signal processing
    - Test high-pass filter removes low frequencies
    - Test energy calculation on known signals
    - Test peak detection with synthetic peaks
    - Test empty buffer handling
    - _Requirements: 2.2_

- [x] 6. Implement Knock Detector component
  - [x] 6.1 Create KnockDetector class with threshold-based detection
    - Implement detect_knock() method to identify knock events from ProcessedSignal
    - Implement set_threshold() and get_threshold() methods
    - Implement set_minimum_interval() method for debouncing
    - Implement debouncing logic to prevent double-counting (50ms minimum interval)
    - Track last knock timestamp to enforce minimum interval
    - Validate knock characteristics (sharp attack, short duration)
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 6.1, 6.2_
  
  - [ ]* 6.2 Write property test for threshold-based noise rejection
    - **Property 3: Threshold-Based Noise Rejection**
    - **Validates: Requirements 2.2, 2.4**
    - Generate random low-energy signals below threshold, verify no knock detected
  
  - [ ]* 6.3 Write property test for sequential knock detection
    - **Property 4: Sequential Knock Detection**
    - **Validates: Requirements 2.3**
    - Generate random sequences of distinct knocks separated by >50ms, verify each detected
  
  - [ ]* 6.4 Write property test for debouncing
    - **Property 5: Debouncing Prevents Double-Counting**
    - **Validates: Requirements 2.5**
    - Generate knock signals within 50ms interval, verify only one counted
  
  - [ ]* 6.5 Write property test for threshold modification
    - **Property 11: Threshold Modification**
    - **Validates: Requirements 6.1**
    - Generate random threshold values, verify setter updates detector threshold
  
  - [ ]* 6.6 Write property test for threshold affects detection
    - **Property 12: Threshold Affects Detection**
    - **Validates: Requirements 6.2**
    - Generate random signals and thresholds, verify detection behavior changes appropriately

- [x] 7. Checkpoint - Verify detection logic works
  - Ensure all tests pass, ask the user if questions arise.

- [x] 8. Implement Count Manager component
  - [x] 8.1 Create CountManager class with session state management
    - Implement increment_count() method returning new count
    - Implement reset_count() method setting count to zero
    - Implement get_current_count() method
    - Implement start_session(), stop_session(), resume_session() methods
    - Implement get_session_state() returning SessionState
    - Implement get_session_duration() calculating elapsed time
    - Implement state machine transitions (Idle → Running → Paused)
    - _Requirements: 3.1, 3.2, 3.4, 5.1, 5.2, 5.3, 5.4_
  
  - [ ]* 8.2 Write property test for count increment accuracy
    - **Property 6: Count Increment Accuracy**
    - **Validates: Requirements 3.1, 3.2**
    - Generate random count values and knock events, verify count increments by exactly 1
  
  - [ ]* 8.3 Write property test for reset clears count
    - **Property 9: Reset Clears Count**
    - **Validates: Requirements 5.1**
    - Generate random count values, verify reset sets count to zero
  
  - [ ]* 8.4 Write property test for stop-resume preserves count
    - **Property 10: Stop-Resume Preserves Count**
    - **Validates: Requirements 5.3, 5.4**
    - Generate random count values, verify stop then resume preserves count unchanged
  
  - [ ]* 8.5 Write unit tests for session state transitions
    - Test all valid state transitions
    - Test invalid state transitions are rejected
    - Test session duration calculation
    - _Requirements: 5.2, 5.3, 5.4_

- [x] 9. Implement User Interface component
  - [x] 9.1 Create terminal-based UI using curses or rich library
    - Implement update_count() to display current count prominently
    - Implement show_knock_feedback() with visual pulse/indicator
    - Implement display_error() for error messages
    - Implement display_status() for session state and device status
    - Implement threshold adjustment controls (keyboard input)
    - Implement session control buttons (start/stop/reset via keyboard)
    - Display audio device connection status
    - Update display within 200ms of count changes
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 5.5, 6.4_
  
  - [ ]* 9.2 Write property test for display reflects count state
    - **Property 7: Display Reflects Count State**
    - **Validates: Requirements 4.2**
    - Generate random count values, verify display shows exact value after update
  
  - [ ]* 9.3 Write property test for device status display
    - **Property 8: Device Status Display Accuracy**
    - **Validates: Requirements 4.5**
    - Generate random device connection states, verify UI displays corresponding status

- [x] 10. Implement error handling and recovery
  - [x] 10.1 Add error handling throughout application
    - Create custom exception classes for different error types
    - Implement error recovery in AudioCapture for device disconnection
    - Implement error recovery in SignalProcessor for invalid data
    - Implement input validation in all components
    - Add logging for errors and recovery attempts
    - Preserve count across all error scenarios
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5_
  
  - [ ]* 10.2 Write property test for error recovery preserves count
    - **Property 13: Error Recovery Preserves Count**
    - **Validates: Requirements 7.1**
    - Generate random errors during counting, verify count remains unchanged
  
  - [ ]* 10.3 Write property test for reconnection preserves count
    - **Property 14: Reconnection Preserves Count**
    - **Validates: Requirements 7.3**
    - Generate random disconnection scenarios, verify count preserved after reconnection
  
  - [ ]* 10.4 Write property test for input validation
    - **Property 15: Input Validation**
    - **Validates: Requirements 7.5**
    - Generate random invalid inputs, verify rejection with descriptive errors
  
  - [ ]* 10.5 Write unit tests for error scenarios
    - Test device not found error
    - Test permission denied error
    - Test buffer overflow handling
    - Test resource exhaustion handling
    - _Requirements: 7.1, 7.2, 7.4_

- [x] 11. Checkpoint - Verify error handling works
  - Ensure all tests pass, ask the user if questions arise.

- [x] 12. Integrate components into main application
  - [x] 12.1 Create main application orchestrator
    - Create KnockCounterApp class that coordinates all components
    - Wire AudioCapture → SignalProcessor → KnockDetector → CountManager → UI
    - Implement main event loop for real-time processing
    - Handle audio buffer flow through pipeline
    - Connect UI controls to CountManager and KnockDetector
    - Implement graceful shutdown on exit
    - _Requirements: All (integration)_
  
  - [ ]* 12.2 Write integration tests for end-to-end flow
    - Test complete flow from audio input to count display
    - Test session control integration
    - Test threshold adjustment integration
    - Test error propagation through components
    - _Requirements: All (integration)_

- [x] 13. Create application entry point and configuration
  - [x] 13.1 Create main.py entry point
    - Parse command-line arguments for configuration
    - Load default configuration values
    - Initialize and start KnockCounterApp
    - Handle keyboard interrupts gracefully
    - _Requirements: 1.1, 6.3_
  
  - [x] 13.2 Create configuration file support
    - Implement config file loading (JSON or YAML)
    - Allow overriding defaults via config file
    - Validate configuration values
    - _Requirements: 6.3_

- [x] 14. Add calibration and testing utilities
  - [x] 14.1 Create calibration utility
    - Implement calibrate() method in KnockDetector using sample audio
    - Create interactive calibration mode in UI
    - Provide real-time audio level visualization for threshold tuning
    - Save calibrated threshold to configuration
    - _Requirements: 6.3, 6.4_
  
  - [ ]* 14.2 Create synthetic audio generator for testing
    - Generate knock-like signals with configurable parameters
    - Generate noise signals for testing rejection
    - Generate edge case signals (silence, clipping)
    - Use in property-based tests for signal generation

- [x] 15. Final checkpoint - End-to-end testing
  - Run complete test suite (unit + property tests)
  - Test with real microphone input
  - Verify all requirements are met
  - Test calibration workflow
  - Test error scenarios with real hardware
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Property-based tests use Hypothesis with minimum 100 iterations
- All property tests must include tag comment: `# Feature: knock-counter, Property N: <property text>`
- Integration happens progressively - each component is tested before integration
- Checkpoints ensure incremental validation and provide opportunities for user feedback
- The UI uses terminal/console interface (curses or rich library) for simplicity
- Real-time performance is critical - audio processing must keep up with capture rate
