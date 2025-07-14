# src/LumInstruments/comms/gpib_adapter.py

from typing import Optional, Type
from LumInstruments.comms.comm_interface import CommInterface
from comms_library import GPIBHandler


class GpibAdapter(CommInterface):
    """
    Adapter for GPIB communication using VISA via GPIBHandler.

    This class provides a high-level interface for communicating with instruments over GPIB.
    It wraps a GPIBHandler instance and exposes methods for opening, closing, writing, reading,
    and querying the instrument, as well as context management and connection status.
    """

    handler: GPIBHandler

    def __init__(
        self,
        gpib_address: int,
        board_number: int = 0,
        use_raw: bool = False,
        timeout_ms: int = 5000,
    ) -> None:
        """
        Initialize the GpibAdapter.

        Args:
            gpib_address (int): Primary GPIB address (0–30).
            board_number (int, optional): VISA board index (e.g., GPIB0, GPIB1...). Defaults to 0.
            use_raw (bool, optional): Use RAW mode if True, otherwise INSTR mode. Defaults to False.
            timeout_ms (int, optional): Timeout in milliseconds. Defaults to 5000.
        """
        self.handler: GPIBHandler = GPIBHandler(
            gpib_address=gpib_address,
            board_number=board_number,
            use_raw=use_raw,
            timeout_ms=timeout_ms
        )
        open()

    def open(self) -> None:
        """
        Open the GPIB connection.
        """
        self.handler.connect()

    def close(self) -> None:
        """
        Close the GPIB connection.
        """
        self.handler.disconnect()

    def write(self, cmd: str) -> None:
        """
        Write a command string to the GPIB instrument.

        Args:
            cmd (str): The command string to send.
        """
        self.handler.write(cmd)

    def read(self) -> str:
        """
        Read a response string from the GPIB instrument.

        Returns:
            str: The response string from the instrument.
        """
        return self.handler.read()

    def query(self, cmd: str) -> str:
        """
        Write a command to the GPIB instrument and read the response.

        Args:
            cmd (str): The command string to send.

        Returns:
            str: The response string from the instrument.
        """
        return self.handler.query(cmd)

    def is_connected(self) -> bool:
        """
        Check if the GPIB connection is currently open.

        Returns:
            bool: True if connected, False otherwise.
        """
        return self.handler.is_connected()

    def __enter__(self) -> "GpibAdapter":
        """
        Enter the runtime context related to this object.
        Opens the GPIB connection and returns self.

        Returns:
            GpibAdapter: The adapter instance.
        """
        self.open()
        return self

    def __exit__(self, exc_type: Optional[Type[BaseException]], exc_val: Optional[BaseException], exc_tb: Optional[object]) -> None:
        """
        Exit the runtime context and close the GPIB connection.

        Args:
            exc_type: Exception type, if raised.
            exc_val: Exception value, if raised.
            exc_tb: Exception traceback, if raised.
        """
        self.close()

    def __str__(self) -> str:
        """
        Return a string representation of the GpibAdapter.

        Returns:
            str: String representation of the underlying handler.
        """
        return str(self.handler)

    def __del__(self) -> None:
        """
        Destructor to ensure the GPIB connection is closed when the adapter is deleted.
        """
        if hasattr(self, 'handler') and self.handler:
            self.close()