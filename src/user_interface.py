"""User interface component for the Knock Counter application."""

import logging
from datetime import datetime, timedelta
from typing import Optional, Callable
from rich.console import Console
from rich.layout import Layout
from rich.panel import Panel
from rich.text import Text
from rich.live import Live
from rich.table import Table
from rich.align import Align
from src.models import SessionState, SessionStatus
import pyfiglet

# Configure logger for this module
logger = logging.getLogger(__name__)


class UserInterface:
    """Terminal-based user interface using the rich library.
    
    Provides real-time display of knock count, session state, device status,
    and visual feedback for knock detection.
    """
    
    def __init__(self):
        """Initialize the user interface."""
        self.console = Console()
        self._count = 0
        self._session_status = SessionStatus.IDLE
        self._device_connected = False
        self._threshold = 0.3
        self._error_message: Optional[str] = None
        self._show_knock_pulse = False
        self._knock_pulse_time: Optional[datetime] = None
        self._session_duration = timedelta()
        self._calibration_mode = False
        self._audio_level = 0.0
        self._calibration_samples_collected = 0
        self._calibration_samples_needed = 50
        logger.info("UserInterface initialized")
        
    def update_count(self, count: int) -> None:
        """Update the displayed knock count.
        
        Args:
            count: The current knock count
        """
        logger.debug(f"UI count updated to {count}")
        self._count = count
        
    def show_knock_feedback(self) -> None:
        """Display visual feedback when a knock is detected.
        
        Shows a brief visual pulse/indicator for 200-300ms.
        """
        logger.debug("Showing knock feedback pulse")
        self._show_knock_pulse = True
        self._knock_pulse_time = datetime.now()
        
    def display_error(self, message: str) -> None:
        """Display an error message.
        
        Args:
            message: The error message to display
        """
        logger.warning(f"Displaying error: {message}")
        self._error_message = message
        
    def clear_error(self) -> None:
        """Clear the current error message."""
        logger.debug("Clearing error message")
        self._error_message = None
        
    def display_status(self, status: str) -> None:
        """Display a status message.
        
        Args:
            status: The status message to display
        """
        # Status is handled through session state updates
        pass
        
    def set_threshold_value(self, value: float) -> None:
        """Set the threshold value for display.
        
        Args:
            value: The threshold value (0.0-1.0)
        """
        self._threshold = value
        
    def get_threshold_value(self) -> float:
        """Get the current threshold value.
        
        Returns:
            The current threshold value
        """
        return self._threshold
        
    def update_session_state(self, state: SessionState) -> None:
        """Update the session state display.
        
        Args:
            state: The current session state
        """
        self._session_status = state.status
        self._count = state.count
        self._session_duration = state.total_duration
        
    def update_device_status(self, connected: bool) -> None:
        """Update the audio device connection status.
        
        Args:
            connected: True if device is connected, False otherwise
        """
        if connected != self._device_connected:
            logger.info(f"Device status changed: {'connected' if connected else 'disconnected'}")
        self._device_connected = connected
    
    def enter_calibration_mode(self) -> None:
        """Enter interactive calibration mode."""
        logger.info("Entering calibration mode")
        self._calibration_mode = True
        self._calibration_samples_collected = 0
        self._audio_level = 0.0
    
    def exit_calibration_mode(self) -> None:
        """Exit calibration mode."""
        logger.info("Exiting calibration mode")
        self._calibration_mode = False
        self._calibration_samples_collected = 0
        self._audio_level = 0.0
    
    def is_calibration_mode(self) -> bool:
        """Check if in calibration mode.
        
        Returns:
            True if in calibration mode, False otherwise
        """
        return self._calibration_mode
    
    def update_audio_level(self, level: float) -> None:
        """Update the current audio level for visualization.
        
        Args:
            level: Audio level (0.0-1.0)
        """
        self._audio_level = max(0.0, min(1.0, level))
    
    def update_calibration_progress(self, samples_collected: int) -> None:
        """Update calibration progress.
        
        Args:
            samples_collected: Number of samples collected so far
        """
        self._calibration_samples_collected = samples_collected
        
    def _create_count_panel(self) -> Panel:
        """Create the main count display panel.
        
        Returns:
            A Panel containing the knock count
        """
        # Check if knock pulse should still be shown (200-300ms duration)
        if self._show_knock_pulse and self._knock_pulse_time:
            elapsed = (datetime.now() - self._knock_pulse_time).total_seconds() * 1000
            if elapsed > 250:  # 250ms pulse duration
                self._show_knock_pulse = False
        
        # Use pyfiglet to create large, beautiful text
        count_str = str(self._count)
        
        # Try different fonts - 'big' is clean and readable
        try:
            figlet = pyfiglet.Figlet(font='big')
            ascii_art = figlet.renderText(count_str)
        except:
            # Fallback if font not available
            figlet = pyfiglet.Figlet(font='standard')
            ascii_art = figlet.renderText(count_str)
        
        style = "bold magenta" if self._show_knock_pulse else "bold cyan"
        
        count_display = Text(ascii_art, style=style)
        
        title = "🔨 KNOCK COUNT 🔨" if self._show_knock_pulse else "KNOCK COUNT"
        border_style = "magenta" if self._show_knock_pulse else "cyan"
        
        return Panel(
            Align.center(count_display, vertical="middle"),
            title=title,
            border_style=border_style,
            padding=(1, 2),
            style=f"bold {border_style}"
        )
        
    def _create_status_panel(self) -> Panel:
        """Create the status information panel.
        
        Returns:
            A Panel containing session and device status
        """
        table = Table.grid(padding=(0, 2))
        table.add_column(justify="right", style="bold")
        table.add_column(justify="left")
        
        # Session status
        status_color = {
            SessionStatus.IDLE: "white",
            SessionStatus.RUNNING: "green",
            SessionStatus.PAUSED: "yellow"
        }.get(self._session_status, "white")
        
        status_text = self._session_status.value.upper()
        table.add_row("Session:", f"[{status_color}]{status_text}[/{status_color}]")
        
        # Device status
        device_color = "green" if self._device_connected else "red"
        device_text = "Connected" if self._device_connected else "Disconnected"
        table.add_row("Device:", f"[{device_color}]{device_text}[/{device_color}]")
        
        # Threshold
        table.add_row("Threshold:", f"{self._threshold:.2f}")
        
        # Session duration
        duration_str = str(self._session_duration).split('.')[0]  # Remove microseconds
        table.add_row("Duration:", duration_str)
        
        return Panel(table, title="Status", border_style="blue")
        
    def _create_controls_panel(self) -> Panel:
        """Create the controls information panel.
        
        Returns:
            A Panel containing keyboard controls
        """
        if self._calibration_mode:
            # Show calibration controls
            controls_text = Text()
            controls_text.append("CALIBRATION MODE\n\n", style="bold yellow")
            controls_text.append("Please remain quiet for background noise measurement.\n")
            controls_text.append("Then perform a few test knocks.\n\n")
            controls_text.append("ESC", style="bold red")
            controls_text.append(" - Cancel Calibration  ")
            controls_text.append("ENTER", style="bold green")
            controls_text.append(" - Complete Calibration")
        else:
            # Show normal controls
            controls_text = Text()
            controls_text.append("S", style="bold green")
            controls_text.append(" - Start  ")
            controls_text.append("P", style="bold yellow")
            controls_text.append(" - Pause  ")
            controls_text.append("R", style="bold red")
            controls_text.append(" - Reset\n")
            controls_text.append("↑", style="bold")
            controls_text.append(" - Increase Threshold  ")
            controls_text.append("↓", style="bold")
            controls_text.append(" - Decrease Threshold\n")
            controls_text.append("C", style="bold cyan")
            controls_text.append(" - Calibrate  ")
            controls_text.append("Q", style="bold red")
            controls_text.append(" - Quit")
        
        return Panel(
            Align.center(controls_text),
            title="Controls",
            border_style="green"
        )
        
    def _create_error_panel(self) -> Optional[Panel]:
        """Create the error message panel if there's an error.
        
        Returns:
            A Panel containing the error message, or None if no error
        """
        if not self._error_message:
            return None
            
        error_text = Text(self._error_message, style="bold red")
        return Panel(
            Align.center(error_text),
            title="⚠ ERROR ⚠",
            border_style="red"
        )
    
    def _create_audio_level_panel(self) -> Panel:
        """Create the audio level visualization panel for calibration.
        
        Returns:
            A Panel containing audio level meter
        """
        # Create a visual bar representing audio level
        bar_width = 40
        filled_width = int(self._audio_level * bar_width)
        empty_width = bar_width - filled_width
        
        # Color based on level
        if self._audio_level < 0.3:
            bar_color = "green"
        elif self._audio_level < 0.7:
            bar_color = "yellow"
        else:
            bar_color = "red"
        
        bar_text = Text()
        bar_text.append("█" * filled_width, style=f"bold {bar_color}")
        bar_text.append("░" * empty_width, style="dim white")
        bar_text.append(f"  {self._audio_level:.2f}")
        
        # Progress indicator
        progress_text = Text()
        progress_text.append(f"\nSamples: {self._calibration_samples_collected}/{self._calibration_samples_needed}\n")
        
        if self._calibration_samples_collected >= self._calibration_samples_needed:
            progress_text.append("✓ Ready to complete calibration", style="bold green")
        else:
            remaining = self._calibration_samples_needed - self._calibration_samples_collected
            progress_text.append(f"Collecting samples... ({remaining} remaining)", style="yellow")
        
        content = Text()
        content.append("Audio Level:\n", style="bold")
        content.append(bar_text)
        content.append(progress_text)
        
        return Panel(
            Align.center(content),
            title="🎤 Calibration",
            border_style="cyan"
        )
        
    def render(self) -> Layout:
        """Render the complete UI layout.
        
        Returns:
            A Layout containing all UI components
        """
        layout = Layout()
        
        if self._calibration_mode:
            # Calibration mode layout
            layout.split_column(
                Layout(name="header", size=3),
                Layout(name="main", ratio=1),
                Layout(name="footer", size=5)
            )
            
            # Header
            header_text = Text("Knock Counter - Calibration Mode", style="bold yellow", justify="center")
            layout["header"].update(Panel(header_text, border_style="yellow"))
            
            # Main area - audio level visualization
            layout["main"].update(self._create_audio_level_panel())
            
            # Footer - controls
            layout["footer"].update(self._create_controls_panel())
            
        else:
            # Normal mode layout
            layout.split_column(
                Layout(name="header", size=3),
                Layout(name="main", ratio=1),
                Layout(name="footer", size=5)
            )
            
            # Header
            header_text = Text("Knock Counter - Cricket Bat Preparation Tool", style="bold white", justify="center")
            layout["header"].update(Panel(header_text, border_style="white"))
            
            # Main area - split into count and status
            layout["main"].split_row(
                Layout(name="count", ratio=2),
                Layout(name="status", ratio=1)
            )
            
            layout["count"].update(self._create_count_panel())
            layout["status"].update(self._create_status_panel())
            
            # Footer - controls and optional error
            if self._error_message:
                layout["footer"].split_column(
                    Layout(name="error", size=3),
                    Layout(name="controls")
                )
                layout["error"].update(self._create_error_panel())
                layout["controls"].update(self._create_controls_panel())
            else:
                layout["footer"].update(self._create_controls_panel())
        
        return layout
        
    def clear_screen(self) -> None:
        """Clear the terminal screen."""
        self.console.clear()
        
    def print_message(self, message: str, style: str = "white") -> None:
        """Print a message to the console.
        
        Args:
            message: The message to print
            style: The style to apply to the message
        """
        self.console.print(message, style=style)
    
    def run(self, app) -> None:
        """Run the UI event loop with keyboard handling.
        
        Args:
            app: The KnockCounterApp instance to control
        """
        from rich.live import Live
        import sys
        import tty
        import termios
        import select
        
        # Save terminal settings
        old_settings = termios.tcgetattr(sys.stdin)
        
        try:
            # Set terminal to raw mode for immediate key capture
            tty.setcbreak(sys.stdin.fileno())
            
            with Live(self.render(), refresh_per_second=10, screen=True) as live:
                while True:
                    # Check for keyboard input (non-blocking)
                    if select.select([sys.stdin], [], [], 0.1)[0]:
                        key = sys.stdin.read(1)
                        
                        # Handle calibration mode keys
                        if self._calibration_mode:
                            if key == '\x1b':  # ESC key
                                app.cancel_calibration()
                            elif key == '\r' or key == '\n':  # ENTER key
                                if app.complete_calibration():
                                    self.clear_error()
                                    self.print_message("Calibration completed!", style="green")
                        else:
                            # Handle normal mode keys
                            if key.lower() == 's':
                                app.start_session()
                            elif key.lower() == 'p':
                                session_state = app.get_count_manager().get_session_state()
                                if session_state.status.value == 'running':
                                    app.stop_session()
                                elif session_state.status.value == 'paused':
                                    app.resume_session()
                            elif key.lower() == 'r':
                                app.reset_session()
                            elif key.lower() == 'c':
                                app.start_calibration()
                            elif key.lower() == 'q':
                                break
                            elif key == '\x1b':  # Arrow keys start with ESC
                                # Read the rest of the arrow key sequence
                                next1 = sys.stdin.read(1)
                                next2 = sys.stdin.read(1)
                                if next1 == '[':
                                    if next2 == 'A':  # Up arrow
                                        app.adjust_threshold(0.05)
                                    elif next2 == 'B':  # Down arrow
                                        app.adjust_threshold(-0.05)
                    
                    # Update the display
                    live.update(self.render())
                    
        finally:
            # Restore terminal settings
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)
