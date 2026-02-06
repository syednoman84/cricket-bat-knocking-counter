"""Count Manager component for session state and knock count management."""

import logging
from datetime import datetime, timedelta
from typing import Optional

from src.models import SessionState, SessionStatus

# Configure logger for this module
logger = logging.getLogger(__name__)


class CountManager:
    """Manages knock count and session state.
    
    The CountManager maintains the current knock count and session state,
    implementing a state machine with transitions between Idle, Running, and Paused states.
    """
    
    def __init__(self):
        """Initialize the CountManager with default state."""
        self._count: int = 0
        self._status: SessionStatus = SessionStatus.IDLE
        self._start_time: Optional[datetime] = None
        self._pause_time: Optional[datetime] = None
        self._total_duration: timedelta = timedelta(0)
        self._accumulated_duration: timedelta = timedelta(0)
        logger.info("CountManager initialized")
    
    def increment_count(self) -> int:
        """Increment the knock count by one.
        
        Returns:
            The new count value after incrementing.
            
        Raises:
            RuntimeError: If session is not in Running state.
        """
        if self._status != SessionStatus.RUNNING:
            logger.error(f"Attempted to increment count in {self._status.value} state")
            raise RuntimeError("Cannot increment count when session is not running")
        
        self._count += 1
        logger.debug(f"Count incremented to {self._count}")
        return self._count
    
    def reset_count(self) -> None:
        """Reset the count to zero and return to Idle state.
        
        This clears the count and resets the session to Idle state,
        clearing all timing information.
        """
        logger.info(f"Resetting count from {self._count} to 0")
        self._count = 0
        self._status = SessionStatus.IDLE
        self._start_time = None
        self._pause_time = None
        self._total_duration = timedelta(0)
        self._accumulated_duration = timedelta(0)
    
    def get_current_count(self) -> int:
        """Get the current knock count.
        
        Returns:
            The current count value.
        """
        return self._count
    
    def start_session(self) -> None:
        """Start a new counting session.
        
        Transitions from Idle to Running state and begins timing.
        
        Raises:
            RuntimeError: If session is not in Idle state.
        """
        if self._status != SessionStatus.IDLE:
            logger.error(f"Attempted to start session from {self._status.value} state")
            raise RuntimeError(f"Cannot start session from {self._status.value} state")
        
        logger.info("Starting new session")
        self._status = SessionStatus.RUNNING
        self._start_time = datetime.now()
        self._accumulated_duration = timedelta(0)
    
    def stop_session(self) -> None:
        """Stop the current session, preserving the count.
        
        Transitions from Running to Paused state and records the pause time.
        
        Raises:
            RuntimeError: If session is not in Running state.
        """
        if self._status != SessionStatus.RUNNING:
            logger.error(f"Attempted to stop session from {self._status.value} state")
            raise RuntimeError(f"Cannot stop session from {self._status.value} state")
        
        logger.info(f"Stopping session with count={self._count}")
        self._status = SessionStatus.PAUSED
        self._pause_time = datetime.now()
        
        # Accumulate the duration up to this point
        if self._start_time:
            self._accumulated_duration += datetime.now() - self._start_time
    
    def resume_session(self) -> None:
        """Resume a paused session, preserving the count.
        
        Transitions from Paused to Running state and resumes timing.
        
        Raises:
            RuntimeError: If session is not in Paused state.
        """
        if self._status != SessionStatus.PAUSED:
            logger.error(f"Attempted to resume session from {self._status.value} state")
            raise RuntimeError(f"Cannot resume session from {self._status.value} state")
        
        logger.info(f"Resuming session with count={self._count}")
        self._status = SessionStatus.RUNNING
        self._start_time = datetime.now()
        self._pause_time = None
    
    def get_session_state(self) -> SessionState:
        """Get the current session state.
        
        Returns:
            SessionState object containing status, count, start time, and duration.
        """
        return SessionState(
            status=self._status,
            count=self._count,
            start_time=self._start_time if self._status == SessionStatus.IDLE else 
                       (self._start_time if self._status == SessionStatus.RUNNING else self._pause_time),
            total_duration=self.get_session_duration()
        )
    
    def get_session_duration(self) -> timedelta:
        """Calculate the total elapsed time for the session.
        
        Returns:
            Total duration as a timedelta. For Running sessions, includes time
            since last start/resume. For Paused sessions, returns accumulated time.
            For Idle sessions, returns zero duration.
        """
        if self._status == SessionStatus.IDLE:
            return timedelta(0)
        elif self._status == SessionStatus.RUNNING:
            if self._start_time:
                current_segment = datetime.now() - self._start_time
                return self._accumulated_duration + current_segment
            return self._accumulated_duration
        else:  # PAUSED
            return self._accumulated_duration
