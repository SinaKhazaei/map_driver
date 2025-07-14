# src/LumInstruments/comms/simulated_adapter.py

from typing import Optional, Callable, Dict
from LumInstruments.comms.comm_interface import CommInterface


class SimulatedAdapter(CommInterface):
    """
    Simulated communication adapter for offline testing, CI, or stubbed instruments.

    This adapter can be used in place of a real instrument connection for testing or development.
    It supports static response maps or dynamic response generation via a handler function.
    Implements the CommInterface contract.
    """
    
    __slots__ = ("_responses", "_response_func", "_connected", "_last_command")

    _responses: Dict[str, str]
    _response_func: Optional[Callable[[str], str]]
    _connected: bool
    _last_command: str

    def __init__(
        self,
        responses: Optional[Dict[str, str]] = None,
        response_func: Optional[Callable[[str], str]] = None
    ) -> None:
        """
        Initialize the simulated adapter.

        Args:
            responses (Optional[Dict[str, str]]): Static map of command → response.
            response_func (Optional[Callable[[str], str]]): Custom function to generate responses.
                If both are provided, response_func takes precedence.
        """
        self._responses: Dict[str, str] = responses or {}
        self._response_func: Optional[Callable[[str], str]] = response_func
        self._connected: bool = False
        self._last_command: str = ""

    def open(self) -> None:
        """
        Simulate opening the connection.
        Sets the internal connected state to True.
        """
        self._connected = True

    def close(self) -> None:
        """
        Simulate closing the connection.
        Sets the internal connected state to False.
        """
        self._connected = False

    def write(self, cmd: str) -> None:
        """
        Simulate writing a command to the instrument.

        Args:
            cmd (str): The command string to send.
        """
        self._last_command = cmd.strip()

    def read(self) -> str:
        """
        Simulate reading a response to the last command.

        Returns:
            str: Simulated response string based on the last command sent.
        """
        return self._get_response(self._last_command)

    def query(self, cmd: str) -> str:
        """
        Simulate sending a command and receiving a response.

        Args:
            cmd (str): The command to query.

        Returns:
            str: Simulated response for the command.
        """
        self.write(cmd)
        return self.read()

    def is_connected(self) -> bool:
        """
        Return whether the adapter is logically 'connected'.

        Returns:
            bool: True if the simulated adapter is connected, False otherwise.
        """
        return self._connected

    def _get_response(self, cmd: str) -> str:
        """
        Internal logic for choosing a response.

        Args:
            cmd (str): The command to respond to.

        Returns:
            str: Response from the custom function if provided, otherwise from the static map.
                Returns "SIMULATED_RESPONSE" if no match is found.
        """
        if self._response_func:
            return self._response_func(cmd)
        return self._responses.get(cmd.strip(), "SIMULATED_RESPONSE")

    def __enter__(self) -> "SimulatedAdapter":
        """
        Enter the runtime context related to this object.
        Opens the simulated connection and returns self.

        Returns:
            SimulatedAdapter: The adapter instance.
        """
        self.open()
        return self

    def __exit__(self, exc_type: Optional[type], exc_val: Optional[BaseException], exc_tb: Optional[object]) -> None:
        """
        Exit the runtime context and close the simulated connection.

        Args:
            exc_type: Exception type, if raised.
            exc_val: Exception value, if raised.
            exc_tb: Exception traceback, if raised.
        """
        self.close()

    def __str__(self) -> str:
        """
        Return a string representation of the simulated adapter.

        Returns:
            str: String showing connection status.
        """
        return f"SimulatedAdapter(connected={self._connected})"

    def __del__(self) -> None:
        """
        Destructor to ensure the simulated connection is closed when the adapter is deleted.
        """
        self.close()
