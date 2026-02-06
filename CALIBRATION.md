# Calibration Guide

## Overview

The Knock Counter includes an interactive calibration feature that helps you set the optimal detection threshold for your specific environment and equipment. This ensures accurate knock detection while minimizing false positives from background noise.

## When to Calibrate

You should calibrate the knock counter when:
- Using the application for the first time
- Changing to a different microphone
- Moving to a different environment (different room, background noise levels)
- Using a different bat or hammer combination
- Detection seems too sensitive (counting background noise) or not sensitive enough (missing knocks)

## How to Calibrate

### Starting Calibration

1. Launch the Knock Counter application
2. Press **C** to enter calibration mode
3. The UI will switch to calibration mode showing:
   - Real-time audio level meter
   - Sample collection progress
   - Calibration instructions

### Calibration Process

The calibration process collects audio samples to analyze your environment:

1. **Background Noise Phase** (first 10-15 seconds):
   - Remain quiet
   - Let the application measure ambient noise levels
   - Avoid making any knocking sounds

2. **Test Knock Phase** (next 10-15 seconds):
   - Perform several test knocks on your bat
   - Use your normal knocking technique
   - Vary the intensity slightly to capture a range

3. **Completion**:
   - Wait until the progress indicator shows enough samples collected
   - The application needs at least 50 samples (typically 5-10 seconds)

### Completing Calibration

Once enough samples are collected:

1. Press **ENTER** to complete calibration
   - The application will calculate the optimal threshold
   - The threshold will be applied immediately
   - The threshold will be saved to your configuration file

2. Press **ESC** to cancel calibration
   - Returns to normal mode without changing the threshold

## How Calibration Works

The calibration algorithm:

1. Collects audio samples during the calibration period
2. Analyzes the energy distribution of the samples
3. Calculates statistical measures (mean, standard deviation)
4. Sets the threshold to: `mean + 2 × standard_deviation`
   - This captures ~95% of background noise
   - Ensures knocks are detected above the noise floor
5. Applies safety bounds (minimum 0.1, maximum 0.95)

## Visual Feedback

During calibration, the UI displays:

- **Audio Level Meter**: Real-time visualization of current audio energy
  - Green: Low level (background noise)
  - Yellow: Medium level (possible knock)
  - Red: High level (strong knock)

- **Progress Indicator**: Shows how many samples have been collected
  - Updates in real-time
  - Indicates when enough samples are available

- **Instructions**: Guides you through the calibration process

## Configuration File

The calibrated threshold is automatically saved to your configuration file (default: `config.json`):

```json
{
  "sample_rate": 44100,
  "buffer_size": 2048,
  "detection_threshold": 0.35,
  "minimum_interval": 50,
  "high_pass_cutoff": 80.0
}
```

You can also manually edit this file to adjust the threshold if needed.

## Tips for Best Results

1. **Quiet Environment**: Calibrate in the same environment where you'll use the application
2. **Consistent Technique**: Use your normal knocking technique during calibration
3. **Multiple Knocks**: Perform 5-10 test knocks to capture variation
4. **Microphone Position**: Keep the microphone in the same position during calibration and use
5. **Re-calibrate**: If detection accuracy changes, run calibration again

## Troubleshooting

### Too Many False Positives
- The threshold may be too low
- Re-calibrate with more emphasis on the quiet background phase
- Manually increase threshold using the ↑ arrow key

### Missing Knocks
- The threshold may be too high
- Re-calibrate with stronger test knocks
- Manually decrease threshold using the ↓ arrow key

### Calibration Fails
- Ensure microphone is connected and working
- Check that you have at least 50 samples collected
- Try calibrating again with clearer distinction between noise and knocks

## Manual Threshold Adjustment

If you prefer not to use calibration, you can manually adjust the threshold:

1. During normal operation, press:
   - **↑** (Up Arrow): Increase threshold by 0.05
   - **↓** (Down Arrow): Decrease threshold by 0.05

2. The current threshold is displayed in the Status panel

3. Find the sweet spot where:
   - Background noise doesn't trigger detection
   - All your knocks are detected reliably

## Command-Line Configuration

You can also set the initial threshold via command-line:

```bash
python main.py --threshold 0.35
```

Or via configuration file:

```bash
python main.py --config my_config.json
```
