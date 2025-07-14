# src/LumInstruments/core/instrument_exceptions.py

class InstrumentError(Exception):
    """
    Base exception for all instrument-related errors.

    All custom instrument exceptions should inherit from this class.
    """
    pass


class ConnectionError(InstrumentError):
    """
    Raised when an instrument cannot be connected to.
    """
    def __init__(self, message: str = "Failed to connect to the instrument.") -> None:
        """
        Args:
            message (str): Error message to display.
        """
        super().__init__(message)


class DisconnectionError(InstrumentError):
    """
    Raised when an instrument cannot be disconnected properly.
    """
    def __init__(self, message: str = "Failed to disconnect from the instrument.") -> None:
        """
        Args:
            message (str): Error message to display.
        """
        super().__init__(message)


class CommunicationError(InstrumentError):
    """
    Raised when a communication failure occurs (write/read/query).
    """
    def __init__(self, message: str = "Communication error with instrument.") -> None:
        """
        Args:
            message (str): Error message to display.
        """
        super().__init__(message)


class TimeoutError(InstrumentError):
    """
    Raised when an operation exceeds the allowed timeout.
    """
    def __init__(self, message: str = "Operation timed out.") -> None:
        """
        Args:
            message (str): Error message to display.
        """
        super().__init__(message)


class CommandError(InstrumentError):
    """
    Raised when an invalid or unsupported command is issued.
    """
    command: str

    def __init__(self, command: str, message: str = "Invalid or unsupported command.") -> None:
        """
        Args:
            command (str): The command that caused the error.
            message (str): Error message to display.
        """
        full_message = f"{message} Command: {command}"
        super().__init__(full_message)
        self.command = command


class InstrumentNotReadyError(InstrumentError):
    """
    Raised when an instrument is not ready for the requested operation.
    """
    def __init__(self, message: str = "Instrument is not ready.") -> None:
        """
        Args:
            message (str): Error message to display.
        """
        super().__init__(message)


class InstrumentBusyError(InstrumentError):
    """
    Raised when the instrument is busy and cannot process the request.
    """
    def __init__(self, message: str = "Instrument is currently busy.") -> None:
        """
        Args:
            message (str): Error message to display.
        """
        super().__init__(message)


class InstrumentSimulationError(InstrumentError):
    """
    Raised for errors related to simulated instruments.
    """
    def __init__(self, message: str = "Simulation error occurred in instrument.") -> None:
        """
        Args:
            message (str): Error message to display.
        """
        super().__init__(message)
