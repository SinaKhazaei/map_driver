# src/LumInstruments/comms/comm_interface.py

from abc import ABC, abstractmethod
from typing import Union

class CommInterface(ABC):
    """
    Abstract base class for communication interfaces to instruments.

    This interface defines the required methods for opening, closing,
    writing to, reading from, and querying an instrument connection.
    """

    @abstractmethod
    def open(self) -> None:
        """
        Open the connection to the instrument.

        Raises:
            Exception: If the connection cannot be opened.
        """
        pass

    @abstractmethod
    def close(self) -> None:
        """
        Close the connection to the instrument.

        Raises:
            Exception: If the connection cannot be closed.
        """
        pass

    @abstractmethod
    def write(self, cmd: Union[str, tuple[str, int]]) -> None:
        """
        Send a command to the instrument.

        For SNMP interfaces, cmd should be a (oid, value) tuple.

        Args:
            cmd (str | tuple): The command string or SNMP (oid, int) tuple.

        Raises:
            Exception: If the command cannot be sent or is unsupported.
        """
        pass

    @abstractmethod
    def read(self) -> str:
        """
        Read a response from the instrument.

        Returns:
            str: The response string from the instrument.

        Raises:
            Exception: If the response cannot be read.
        """
        pass

    @abstractmethod
    def query(self, cmd: str) -> str:
        """
        Send a command to the instrument and return its response.

        Args:
            cmd (str): The command string to send.

        Returns:
            str: The response string from the instrument.

        Raises:
            Exception: If the command cannot be sent or the response cannot be read.
        """
        pass
    
    def flush(self) -> None:
        """
        Flush the buffer of the communication channel.
        
        Raises:
            Exception: If the buffer cannot be flushed.
        """
        pass

    def is_connected(self) -> bool:
        """
        Check the connection status to the instrument.

        Returns:
            bool: True if connected, False otherwise.
        """
        return True
