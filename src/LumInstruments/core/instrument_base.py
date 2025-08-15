# src/LumInstruments/core/instrument_base.py

from abc import ABC, abstractmethod
from typing import Optional, Dict, Union
from LumInstruments.comms.comm_interface import CommInterface
from LumInstruments.comms.comm_factory import CommFactory


class InstrumentBase(ABC):
    """
    Extensible base class for instrument drivers.

    Handles interface abstraction, connection lifecycle, and standardized
    command/query behavior. Subclasses are responsible for implementing
    device-specific initialization and metadata.
    """

    supported_interfaces: set[str] = {"tcp", "gpib", "snmp","sim"}
    MAX_BYTES: int = 1024
    comm: CommInterface
    _instrument_data: Dict[str, str]

    def __init__(
        self,
        interface_or_comm: str | CommInterface,
        address: Optional[str] = None,
        auto_open: bool = True,
        **kwargs
    ) -> None:
        """
        Initialize the instrument base.

        Args:
            interface_or_comm (str | CommInterface): Interface type (e.g. "tcp") or existing CommInterface.
            address (Optional[str]): Instrument address (e.g. "192.168.0.10:4000").
            auto_open (bool): Whether to open the connection on init. Defaults to True.
            **kwargs: Extra parameters forwarded to CommFactory.

        Raises:
            ValueError: If the interface type is not allowed.
            TypeError: If the argument is not a string or CommInterface.
        """
        self._instrument_data: Dict[str, str] = {}

        if isinstance(interface_or_comm, CommInterface):
            self.comm: CommInterface = interface_or_comm
        elif isinstance(interface_or_comm, str):
            if interface_or_comm not in self.supported_interfaces:
                raise ValueError(f"Interface '{interface_or_comm}' not allowed for this instrument.")
            self.comm: CommInterface = CommFactory.create(interface_or_comm, address, **kwargs)
        else:
            raise TypeError("Expected a CommInterface or a string interface type.")

        if auto_open:
            self.comm.open()

    def is_connected(self) -> bool:
        """
        Check if the instrument is currently connected.

        Returns:
            bool: True if connected, False otherwise.
        """
        return self.comm.is_connected()

    def send(self, command: Union[str, tuple[str, int]]) -> None:
        """
        Send a command to the instrument.

        Args:
            command (str | tuple): The command string or SNMP (oid, int) tuple.
        """
        self.comm.write(command)

    def receive(self) -> str:
        """
        Receive a response from the instrument.

        Returns:
            str: The response string from the instrument.
        """
        return self.comm.read()

    def query(self, command: str) -> str:
        """
        Send a command and return the response.

        Args:
            command (str): The command string to send.

        Returns:
            str: The response string from the instrument.
        """
        return self.comm.query(command)

    def dispose(self) -> None:
        """
        Close the instrument connection and release resources.
        """
        self.comm.close()

    def __enter__(self) -> "InstrumentBase":
        """
        Enter the runtime context and open the instrument connection.

        Returns:
            InstrumentBase: The instrument instance.
        """
        self.comm.open()
        return self

    def __exit__(self, exc_type: Optional[type], exc_val: Optional[BaseException], exc_tb: Optional[object]) -> None:
        """
        Exit the runtime context and close the instrument connection.

        Args:
            exc_type: Exception type, if raised.
            exc_val: Exception value, if raised.
            exc_tb: Exception traceback, if raised.
        """
        self.dispose()

    def __del__(self) -> None:
        """
        Destructor to ensure the instrument connection is closed when the object is deleted.
        """
        try:
            if self.is_connected():
                self.dispose()
        except Exception:
            pass

    @property
    def instrument_data(self) -> Dict[str, str]:
        """
        Lazily populated instrument metadata.
        Subclasses should implement populate_instrument_data().

        Returns:
            Dict[str, str]: Instrument metadata key-value pairs.
        """
        if not self._instrument_data:
            self._instrument_data |= self.populate_instrument_data()
        return self._instrument_data
    
    @property
    def connection_type(self) -> str:
        """
        Returns the type of communication interface used (e.g., "tcp", "gpib", "sim").

        Returns:
            str: The lower-case name of the communication interface.
        """
        return type(self.comm).__name__.lower()

    @abstractmethod
    def initialize(self) -> None:
        """
        Initialize the instrument to a known state.
        """
        pass

    @abstractmethod
    def populate_instrument_data(self) -> Dict[str, str]:
        """
        Return key-value metadata from the instrument (e.g., IDN, version).

        Returns:
            Dict[str, str]: Instrument metadata key-value pairs.
        """
        pass