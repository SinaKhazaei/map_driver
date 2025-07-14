from abc import ABC, abstractmethod
from typing import Optional
from LumInstruments.core.instrument_base import InstrumentBase
from LumInstruments.comms.comm_interface import CommInterface

class SwitchBase(InstrumentBase, ABC):
    """
    Abstract base class for optical or electrical switch modules.

    This class defines a uniform interface for switch drivers that support:
      - 1xN switching (one input to one of many outputs)
      - MxN crossbar switching (arbitrary input-to-output connections)

    Subclasses must implement concrete logic for port setting and querying
    based on their SCPI or native control protocol.
    """

    def __init__(
        self,
        interface_or_comm: str | CommInterface,
        address: Optional[str] = None,
        auto_open: bool = True,
        **kwargs
    ) -> None:
        """
        Initialize the base switch driver.

        Args:
            interface_or_comm (str): Communication type (e.g., "tcp", "gpib") or a CommInterface instance.
            address (Optional[str]): Address string, e.g. "192.168.0.10:4000".
            auto_open (bool): Whether to open the connection during init. Defaults to True.
            **kwargs: Additional arguments passed to the communication factory.
        """
        super().__init__(interface_or_comm, address, auto_open, **kwargs)

    @abstractmethod
    def set_port(self, port: int) -> None:
        """
        Set the active output port (for 1xN switches).

        Args:
            port (int): Port number to activate.
        """
        pass

    @abstractmethod
    def set_crosspoint(self, input_port: int, output_port: int) -> None:
        """
        Set a crosspoint connection from input to output (for MxN switches).

        Args:
            input_port (int): Input port number.
            output_port (int): Output port number.
        """
        pass

    @abstractmethod
    def get_port(self) -> int:
        """
        Get the currently selected port (for 1xN switches).

        Returns:
            int: Currently active output port number.
        """
        pass

    @abstractmethod
    def get_input_for_output(self, output_port: int) -> int:
        """
        Get the input port currently routed to a specific output port.

        Args:
            output_port (int): Output port number to query.

        Returns:
            int: Input port number connected to the given output.
        """
        pass
