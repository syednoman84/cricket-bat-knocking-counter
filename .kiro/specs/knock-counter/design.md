# Design Document: Knock Counter

## Overview

The Knock Counter is a real-time audio processing application that detects and counts knock sounds during cricket bat preparation. The system uses digital signal processing techniques to identify the distinctive acoustic signature of a wooden hammer striking a cricket bat, filtering out background noise and maintaining an accurate count throughout the knocking session.

The application follows a pipeline architecture where audio flows from capture through detection to display:
1. Audio capture from microphone
2. Signal processing and knock detection
3. Count management and state tracking
4. User interface display and controls

The design emphasizes real-time performance, accuracy, and user control over detection sensitivity.

## Architecture

### System Components

```mermaid
graph TB
    MIC[Microphone] --> AC[Audio Capture]
    AC --> AB[Audio Buffer]
    AB --> SP[Signal Processor]
    SP --> KD[Knock Detector]
    KD --> CM[Count Manager]
    CM --> UI[User Interface]
    UI --> UC[User Controls]
    UC --> CM
    UC --> KD
    
    style MIC fill:#e1f5ff
    style UI fill:#ffe1e1
    style KD fill:#e1ffe1
```

### Component Responsibilities

- **Audio Capture**: Interfaces with the operating system's audio API to capture microphone input
- **Audio Buffer**: Maintains a sliding window of recent audio samples for processing
- **Signal Processor**: Applies filtering and feature extraction to raw audio data
- **Knock Detector**: Analyzes processed audio to identify knock events using threshold-based detection
- **Count Manager**: Maintains session state including current count and session status
- **User Interface**: Displays count and provides controls for user interaction
- **User Controls**: Handles user input for start/stop/reset and threshold adjustment

## Components and Interfaces

### Audio Capture Component

**Purpose**: Capture audio from the system microphone in real-time

**Interface**:
```
AudioCapture:
  - initialize(sampleRate: Integer, bufferSize: Integer) -> Result<AudioCapture, Error>
  - start() -> Result<Void, Error>
  - stop() -> Result<Void, Error>
  - getNextBuffer() -> Result<AudioBuffer, Error>
  - isDeviceAvailable() -> Boolean
  - getSupportedSampleRates() -> List<Integer>
```

**Implementation Notes**:
- Use platform-specific audio APIs (e.g., Web Audio API for browser, PyAudio for Python, PortAudio for native)
- Default sample rate: 44.1kHz (standard for audio processing)
- Buffer size: 1024-2048 samples (provides ~23-46ms latency at 44.1kHz)
- Non-blocking operation to prevent UI freezing

### Signal Processor Component

**Purpose**: Process raw audio data to extract features relevant for knock detection

**Interface**:
```
SignalProcessor:
  - processBuffer(buffer: AudioBuffer) -> ProcessedSignal
  - calculateEnergy(buffer: AudioBuffer) -> Float
  - applyHighPassFilter(buffer: AudioBuffer, cutoffFreq: Float) -> AudioBuffer
  - detectPeaks(signal: ProcessedSignal, threshold: Float) -> List<Peak>
```

**Processing Pipeline**:
1. **High-pass filter**: Remove low-frequency noise (cutoff ~80Hz) to eliminate rumble and handling noise
2. **Energy calculation**: Compute short-term energy using RMS (Root Mean Square) over sliding windows
3. **Peak detection**: Identify sudden energy increases that indicate potential knocks

**Key Parameters**:
- Window size: 20-50ms (optimal for transient detection)
- High-pass cutoff: 80-100Hz
- Energy calculation: RMS over window

### Knock Detector Component

**Purpose**: Identify knock events from processed audio signals

**Interface**:
```
KnockDetector:
  - detectKnock(signal: ProcessedSignal) -> Option<KnockEvent>
  - setThreshold(threshold: Float) -> Void
  - getThreshold() -> Float
  - setMinimumInterval(intervalMs: Integer) -> Void
  - calibrate(samples: List<AudioBuffer>) -> Float
```

**Detection Algorithm**:
1. Compare signal energy against threshold
2. Detect rising edge (energy crosses threshold from below)
3. Enforce minimum interval (50ms) to prevent double-counting
4. Validate knock characteristics (duration, shape)

**Knock Characteristics**:
- Sharp attack (energy rises quickly)
- Short duration (typically 10-30ms)
- Rapid decay
- Energy concentrated in mid-high frequencies (200Hz-4kHz)

**State Management**:
- Track time of last detected knock
- Maintain threshold value
- Store minimum interval setting

### Count Manager Component

**Purpose**: Manage knock count and session state

**Interface**:
```
CountManager:
  - incrementCount() -> Integer
  - resetCount() -> Void
  - getCurrentCount() -> Integer
  - startSession() -> Void
  - stopSession() -> Void
  - resumeSession() -> Void
  - getSessionState() -> SessionState
  - getSessionDuration() -> Duration
```

**State Machine**:
```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Running : start()
    Running --> Paused : stop()
    Paused --> Running : resume()
    Running --> Idle : reset()
    Paused --> Idle : reset()
```

**Session State**:
- **Idle**: Initial state, count is zero, not detecting
- **Running**: Actively detecting and counting knocks
- **Paused**: Detection stopped, count preserved

### User Interface Component

**Purpose**: Display count and provide user controls

**Interface**:
```
UserInterface:
  - updateCount(count: Integer) -> Void
  - showKnockFeedback() -> Void
  - displayError(message: String) -> Void
  - displayStatus(status: String) -> Void
  - setThresholdValue(value: Float) -> Void
  - getThresholdValue() -> Float
```

**Display Elements**:
- Large, prominent count display (primary focus)
- Visual knock indicator (brief flash/animation on detection)
- Session controls (Start, Stop, Reset buttons)
- Threshold adjustment slider
- Audio device status indicator
- Optional: Real-time audio level meter for calibration

**Visual Feedback**:
- Count updates within 200ms of detection
- Brief visual pulse on each knock (200-300ms duration)
- Color coding for session state (green=running, yellow=paused, gray=idle)

## Data Models

### AudioBuffer
```
AudioBuffer:
  - samples: Array<Float>        // Audio sample values (-1.0 to 1.0)
  - sampleRate: Integer          // Samples per second
  - timestamp: Timestamp         // Capture time
  - channelCount: Integer        // Number of audio channels (typically 1 for mono)
```

### ProcessedSignal
```
ProcessedSignal:
  - energy: Float                // RMS energy level
  - peaks: Array<Peak>           // Detected energy peaks
  - timestamp: Timestamp         // Processing time
  - filteredSamples: Array<Float> // High-pass filtered audio
```

### Peak
```
Peak:
  - amplitude: Float             // Peak energy value
  - timestamp: Timestamp         // Time of peak
  - duration: Integer            // Peak duration in milliseconds
```

### KnockEvent
```
KnockEvent:
  - timestamp: Timestamp         // Time of knock detection
  - confidence: Float            // Detection confidence (0.0-1.0)
  - energy: Float                // Knock energy level
```

### SessionState
```
SessionState:
  - status: Enum(Idle, Running, Paused)
  - count: Integer               // Current knock count
  - startTime: Option<Timestamp> // Session start time
  - totalDuration: Duration      // Cumulative running time
```

### Configuration
```
Configuration:
  - sampleRate: Integer          // Audio sample rate (default: 44100)
  - bufferSize: Integer          // Audio buffer size (default: 2048)
  - detectionThreshold: Float    // Knock detection threshold (default: 0.3)
  - minimumInterval: Integer     // Minimum ms between knocks (default: 50)
  - highPassCutoff: Float        // High-pass filter cutoff Hz (default: 80)
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*


### Property 1: Sample Rate Support
*For any* sample rate value between 16,000 and 48,000 Hz, the Audio Capture component should successfully initialize with that sample rate.
**Validates: Requirements 1.5**

### Property 2: Audio Buffer Integrity
*For any* sequence of audio buffers captured during a session, all samples should be preserved in order without dropping any data.
**Validates: Requirements 1.4**

### Property 3: Threshold-Based Noise Rejection
*For any* audio signal with energy below the Detection_Threshold, the Knock Detector should not detect a knock event and the count should remain unchanged.
**Validates: Requirements 2.2, 2.4**

### Property 4: Sequential Knock Detection
*For any* sequence of distinct knock signals separated by more than the minimum interval, the Knock Detector should detect each knock individually.
**Validates: Requirements 2.3**

### Property 5: Debouncing Prevents Double-Counting
*For any* knock signal that persists or repeats within the minimum interval (50ms), only one knock event should be counted.
**Validates: Requirements 2.5**

### Property 6: Count Increment Accuracy
*For any* current count value and any detected knock event, incrementing the count should result in exactly count + 1.
**Validates: Requirements 3.1, 3.2**

### Property 7: Display Reflects Count State
*For any* count value in the Count Manager, the Count Display should show that exact value after an update.
**Validates: Requirements 4.2**

### Property 8: Device Status Display Accuracy
*For any* Audio Input Device connection state (connected/disconnected), the User Interface should display the corresponding status.
**Validates: Requirements 4.5**

### Property 9: Reset Clears Count
*For any* count value, executing a reset operation should set the count to zero.
**Validates: Requirements 5.1**

### Property 10: Stop-Resume Preserves Count
*For any* count value, stopping the session and then resuming should preserve the count unchanged.
**Validates: Requirements 5.3, 5.4**

### Property 11: Threshold Modification
*For any* valid threshold value, setting the threshold should update the detector's threshold to that exact value.
**Validates: Requirements 6.1**

### Property 12: Threshold Affects Detection
*For any* audio signal with energy E, if the threshold is set below E, the signal should be detectable as a knock; if the threshold is set above E, the signal should not be detected.
**Validates: Requirements 6.2**

### Property 13: Error Recovery Preserves Count
*For any* count value, if an audio processing error occurs and recovery is attempted, the count should remain unchanged.
**Validates: Requirements 7.1**

### Property 14: Reconnection Preserves Count
*For any* count value, if the audio device disconnects and then reconnects, the count should be preserved.
**Validates: Requirements 7.3**

### Property 15: Input Validation
*For any* invalid user input (negative threshold, invalid sample rate, etc.), the system should reject the input and return a descriptive error.
**Validates: Requirements 7.5**

## Error Handling

### Error Categories

**Audio Device Errors**:
- Device not found/unavailable
- Device disconnected during operation
- Permission denied (microphone access)
- Unsupported sample rate or configuration

**Processing Errors**:
- Buffer overflow/underflow
- Invalid audio data
- Processing timeout
- Resource exhaustion

**User Input Errors**:
- Invalid threshold value (negative, out of range)
- Invalid sample rate
- Invalid buffer size

### Error Handling Strategy

**Graceful Degradation**:
- Preserve count on all errors
- Maintain session state across recoverable errors
- Provide clear error messages to user
- Attempt automatic recovery where possible

**Error Recovery**:
1. **Device Disconnection**: Pause detection, preserve count, notify user, attempt reconnection
2. **Processing Error**: Log error, skip problematic buffer, continue with next buffer
3. **Resource Exhaustion**: Reduce buffer size, lower sample rate if possible, notify user
4. **Invalid Input**: Reject input, maintain current configuration, display validation error

**Error Reporting**:
- User-facing: Clear, actionable error messages in UI
- Developer-facing: Detailed error logs with context
- Error codes for programmatic handling

## Testing Strategy

### Dual Testing Approach

The testing strategy employs both unit tests and property-based tests to ensure comprehensive coverage:

- **Unit tests**: Verify specific examples, edge cases, and error conditions
- **Property-based tests**: Verify universal properties across randomized inputs

### Unit Testing Focus

Unit tests should focus on:
- Specific examples demonstrating correct behavior (e.g., detecting a known knock pattern)
- Edge cases (e.g., count at maximum value, empty audio buffers, zero-length signals)
- Error conditions (e.g., device unavailable, invalid configuration)
- Integration points between components (e.g., detector triggering count increment)
- State transitions (e.g., Idle → Running → Paused)

Avoid writing excessive unit tests for scenarios that property tests cover through randomization.

### Property-Based Testing

**Library Selection**:
- **Python**: Use Hypothesis
- **JavaScript/TypeScript**: Use fast-check
- **Java**: Use jqwik
- **Rust**: Use proptest

**Configuration**:
- Minimum 100 iterations per property test (due to randomization)
- Each property test must reference its design document property
- Tag format: `Feature: knock-counter, Property {number}: {property_text}`

**Property Test Coverage**:

Each correctness property (1-15) should be implemented as a property-based test:

1. **Property 1** (Sample Rate Support): Generate random sample rates in range [16000, 48000], verify initialization succeeds
2. **Property 2** (Buffer Integrity): Generate random audio buffer sequences, verify all samples preserved
3. **Property 3** (Noise Rejection): Generate random low-energy signals below threshold, verify no detection
4. **Property 4** (Sequential Detection): Generate random sequences of knock signals, verify each detected
5. **Property 5** (Debouncing): Generate knock signals within minimum interval, verify single detection
6. **Property 6** (Count Increment): Generate random count values and knock events, verify count + 1
7. **Property 7** (Display Accuracy): Generate random count values, verify display matches
8. **Property 8** (Device Status): Generate random device states, verify UI reflects state
9. **Property 9** (Reset): Generate random count values, verify reset sets to zero
10. **Property 10** (Stop-Resume): Generate random count values, verify stop-resume preserves count
11. **Property 11** (Threshold Modification): Generate random threshold values, verify setter updates value
12. **Property 12** (Threshold Detection): Generate random signals and thresholds, verify detection behavior
13. **Property 13** (Error Recovery): Generate random errors during counting, verify count preserved
14. **Property 14** (Reconnection): Generate random disconnection scenarios, verify count preserved
15. **Property 15** (Input Validation): Generate random invalid inputs, verify rejection with errors

### Integration Testing

Integration tests should verify:
- End-to-end flow: audio capture → processing → detection → count update → display
- Real audio file processing with known knock patterns
- Multi-component interactions under various session states
- Performance under realistic audio loads

### Test Data

**Synthetic Audio Generation**:
- Generate knock-like signals (sharp attack, short duration, rapid decay)
- Generate noise signals (random, low-energy, continuous)
- Generate edge cases (silence, clipping, DC offset)

**Real Audio Samples**:
- Record actual bat knocking sounds for validation
- Include various bat types, hammer types, and environments
- Use for calibration and threshold tuning
