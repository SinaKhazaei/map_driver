# src/LumInstruments/comms/socket_adapter.py

from typing import Optional, Type
from LumInstruments.comms.comm_interface import CommInterface
from comms_library import tcpipHandler


class TcpSocketAdapter(CommInterface):
    """
    Adapter for TCP/IP socket-based communication with instruments.

    This class wraps a tcpipHandler instance to provide a clean, unified interface for use in
    instrument drivers. It supports context management, connection status checking, and
    standard read/write/query operations.
    """

    handler: tcpipHandler

    def __init__(
        self,
        ip: str,
        port: int,
        type: str = "tcp",
        ip_type: str = "ipv4",
        connect_timeout: float = 10.0,
        socket_timeout: float = 10.0,
    ) -> None:
        """
        Initialize the TCP socket adapter.

        Args:
            ip (str): IP address of the instrument.
            port (int): Port number to connect to.
            type (str, optional): "tcp" or "udp" (default is "tcp").
            ip_type (str, optional): "ipv4" or "ipv6" (default is "ipv4").
            connect_timeout (float, optional): Connection timeout in seconds. Defaults to 10.0.
            socket_timeout (float, optional): Read/write timeout in seconds. Defaults to 10.0.
        """
        self.handler: tcpipHandler = tcpipHandler(
            ip=ip,
            port=port,
            type=type,
            ip_type=ip_type,
            connect_timeout=connect_timeout,
            socket_timeout=socket_timeout,
        )

    def open(self) -> None:
        """
        Open (reconnect) the TCP socket connection to the instrument.
        """
        self.handler.reconnect()

    def close(self) -> None:
        """
        Close the TCP socket connection.
        """
        self.handler.close()

    def write(self, cmd: str) -> None:
        """
        Send a command string over the socket.

        Args:
            cmd (str): The command to send to the instrument.
        """
        self.handler.sendall(cmd)

    def read(self) -> str:
        """
        Read a response string from the instrument.

        Returns:
            str: The response string from the instrument.
        """
        return self.handler.receive()

    def query(self, cmd: str) -> str:
        """
        Send a command and immediately read the response from the instrument.

        Args:
            cmd (str): The query command to send.

        Returns:
            str: The instrument's response.
        """
        return self.handler.send_and_receive(cmd)

    def is_connected(self) -> bool:
        """
        Check if the socket is currently connected.

        Returns:
            bool: True if connected, False otherwise.
        """
        return self.handler.isConnected()
    
    def flush(self) -> None:
        """
        Flush any data currently waiting in the input buffer.
        """
        self.handler.flush()

    def __enter__(self) -> "TcpSocketAdapter":
        """
        Enter the runtime context related to this object.
        Opens the TCP socket connection and returns self.

        Returns:
            TcpSocketAdapter: The adapter instance.
        """
        self.open()
        return self

    def __exit__(self, exc_type: Optional[Type[BaseException]], exc_val: Optional[BaseException], exc_tb: Optional[object]) -> None:
        """
        Exit the runtime context and close the TCP socket connection.

        Args:
            exc_type: Exception type, if raised.
            exc_val: Exception value, if raised.
            exc_tb: Exception traceback, if raised.
        """
        self.close()

    def __str__(self) -> str:
        """
        Return a string representation of the adapter.

        Returns:
            str: Debug string from the handler.
        """
        return str(self.handler)

    def __del__(self) -> None:
        """
        Destructor to ensure the TCP socket connection is closed when the adapter is deleted.
        """
        try:
            self.close()
        except Exception:
            pass        