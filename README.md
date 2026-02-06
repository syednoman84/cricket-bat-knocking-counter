# Knock Counter

An audio-based application for detecting and counting knock sounds during cricket bat preparation.

## Installation

```bash
pip install -r requirements.txt
```

## Usage

Run the application with default settings:

```bash
python main.py
```
This will start the app with default settings. Make sure your microphone is connected!

## Useful options:

```bash
# Adjust detection sensitivity
python main.py --threshold 0.4

# Use a config file
python main.py --config config.example.json

# See all options
python main.py --help
```

## Once the app is running:

```bash
# Space:
Start/Stop counting

# R: 
Reset count

# C: 
Enter calibration mode (recommended first time!)

# ↑/↓: 
Adjust threshold manually

# Q:
Quit

# First-time setup:

- Run python main.py
- Press C to calibrate
- Stay quiet for 10 seconds (measures background noise)
- Do 5-10 test knocks
- Press Enter to save the calibrated threshold
- The app will display your knock count in real-time as you knock on the bat!
```

### Command-Line Options

```bash
python main.py --help
```

Available options:
- `--sample-rate`: Audio sample rate in Hz (16000-48000, default: 44100)
- `--buffer-size`: Audio buffer size in samples (default: 2048)
- `--threshold`: Knock detection threshold (0.0-1.0, default: 0.3)
- `--min-interval`: Minimum interval between knocks in milliseconds (default: 50)
- `--high-pass-cutoff`: High-pass filter cutoff frequency in Hz (default: 80.0)
- `--config`: Path to configuration file (JSON or YAML)
- `--log-level`: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
- `--log-file`: Path to log file

### Configuration File

You can use a configuration file to set default values:

```bash
python main.py --config config.json
```

Example configuration file (`config.example.json`):

```json
{
  "sample_rate": 44100,
  "buffer_size": 2048,
  "detection_threshold": 0.3,
  "minimum_interval": 50,
  "high_pass_cutoff": 80.0
}
```

Command-line arguments override configuration file values.

## Development

Install development dependencies:

```bash
pip install -e ".[dev]"
```

## Running Tests

```bash
pytest
```

## Project Structure

- `src/` - Source code
- `tests/` - Test suite
- `config/` - Configuration files
- `main.py` - Application entry point

## Screenshots
![alt text](image.png)

![alt text](image-1.png)