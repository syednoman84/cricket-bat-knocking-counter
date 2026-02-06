#!/usr/bin/env python3
"""Main entry point for the Knock Counter application."""

import argparse
import logging
import signal
import sys
import threading
from pathlib import Path

from src.knock_counter_app import KnockCounterApp
from src.models import Configuration
from src.exceptions import KnockCounterError


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


def parse_arguments():
    """Parse command-line arguments.
    
    Returns:
        Parsed arguments namespace
    """
    parser = argparse.ArgumentParser(
        description='Knock Counter - Audio-based knock detection for cricket bat preparation',
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    
    # Audio configuration
    parser.add_argument(
        '--sample-rate',
        type=int,
        default=44100,
        help='Audio sample rate in Hz (16000-48000)'
    )
    
    parser.add_argument(
        '--buffer-size',
        type=int,
        default=2048,
        help='Audio buffer size in samples'
    )
    
    # Detection configuration
    parser.add_argument(
        '--threshold',
        type=float,
        default=0.3,
        help='Knock detection threshold (0.0-1.0)'
    )
    
    parser.add_argument(
        '--min-interval',
        type=int,
        default=50,
        help='Minimum interval between knocks in milliseconds'
    )
    
    parser.add_argument(
        '--high-pass-cutoff',
        type=float,
        default=80.0,
        help='High-pass filter cutoff frequency in Hz'
    )
    
    # Configuration file
    parser.add_argument(
        '--config',
        type=str,
        help='Path to configuration file (JSON or YAML)'
    )
    
    # Logging
    parser.add_argument(
        '--log-level',
        type=str,
        default='INFO',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'],
        help='Logging level'
    )
    
    parser.add_argument(
        '--log-file',
        type=str,
        help='Path to log file (logs to stdout if not specified)'
    )
    
    return parser.parse_args()


def load_configuration(args):
    """Load configuration from arguments and optional config file.
    
    Args:
        args: Parsed command-line arguments
        
    Returns:
        Configuration object
        
    Raises:
        ValueError: If configuration values are invalid
    """
    # Start with command-line arguments
    config_dict = {
        'sample_rate': args.sample_rate,
        'buffer_size': args.buffer_size,
        'detection_threshold': args.threshold,
        'minimum_interval': args.min_interval,
        'high_pass_cutoff': args.high_pass_cutoff
    }
    
    # Load from config file if specified
    if args.config:
        from config import load_config_file
        file_config = load_config_file(args.config)
        # Command-line arguments override config file
        config_dict.update({k: v for k, v in file_config.items() if k in config_dict and getattr(args, k.replace('_', '-'), None) is None})
    
    # Create and validate configuration
    try:
        config = Configuration(**config_dict)
        logger.info(f"Configuration loaded: sample_rate={config.sample_rate}, "
                   f"buffer_size={config.buffer_size}, threshold={config.detection_threshold}, "
                   f"min_interval={config.minimum_interval}, high_pass_cutoff={config.high_pass_cutoff}")
        return config
    except (ValueError, TypeError) as e:
        logger.error(f"Invalid configuration: {e}")
        raise ValueError(f"Configuration error: {e}")


def setup_logging(args):
    """Configure logging based on arguments.
    
    Args:
        args: Parsed command-line arguments
    """
    # Set log level
    log_level = getattr(logging, args.log_level.upper())
    logging.getLogger().setLevel(log_level)
    
    # Add file handler if log file specified
    if args.log_file:
        file_handler = logging.FileHandler(args.log_file)
        file_handler.setLevel(log_level)
        file_handler.setFormatter(
            logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        )
        logging.getLogger().addHandler(file_handler)
        logger.info(f"Logging to file: {args.log_file}")


def main():
    """Main entry point for the application."""
    # Parse arguments
    args = parse_arguments()
    
    # Setup logging
    setup_logging(args)
    
    logger.info("Starting Knock Counter application")
    
    # Load configuration
    try:
        config = load_configuration(args)
    except ValueError as e:
        logger.error(f"Failed to load configuration: {e}")
        sys.exit(1)
    
    # Create application instance
    app = KnockCounterApp(config)
    
    # Set config file path for saving calibrated settings
    if args.config:
        app.set_config_file_path(args.config)
    else:
        app.set_config_file_path('config.json')
    
    # Setup signal handlers for graceful shutdown
    shutdown_event = threading.Event()
    
    def signal_handler(signum, frame):
        """Handle interrupt signals for graceful shutdown."""
        logger.info(f"Received signal {signum}, initiating shutdown...")
        shutdown_event.set()
        app.shutdown()
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Initialize application
    if not app.initialize():
        logger.error("Failed to initialize application")
        sys.exit(1)
    
    # Start the application in a separate thread
    app_thread = threading.Thread(target=app.run, daemon=True)
    app_thread.start()
    
    # Get UI and run it in main thread
    ui = app.get_ui()
    
    try:
        # Run UI event loop (this blocks until UI exits)
        ui.run(app)
        
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received")
        
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        
    finally:
        # Ensure clean shutdown
        logger.info("Shutting down application")
        shutdown_event.set()
        app.shutdown()
        
        # Wait for app thread to finish
        app_thread.join(timeout=2.0)
        
        logger.info("Application shutdown complete")


if __name__ == '__main__':
    main()
