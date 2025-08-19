# src/LumInstruments/comms/snmp_adapter.py

#from typing import Optional, Type
#from LumInstruments.comms.comm_interface import CommInterface
#from comms_library import snmpHandler
#
#
#class SnmpAdapter(CommInterface):
#    """
#    Adapter for SNMP communication using pysnmp via snmpHandler.
#
#    This class provides a high-level interface for communicating with SNMP-managed devices.
#    """
#
#    handler: snmpHandler
#
#    def __init__(
#        self,
#        ip: str,
#        community: str = "public",
#        port: int = 161,
#        version: int = 1,
#    ) -> None:
#        """
#        Initialize the SNMP adapter.
#
#        Args:
#            ip (str): IP address of the SNMP device.
#            community (str, optional): SNMP community string. Defaults to 'public'.
#            port (int, optional): SNMP UDP port. Defaults to 161.
#            version (int, optional): SNMP version (1 or 2). Defaults to 1.
#        """
#        self.handler = snmpHandler(ip, community, port, version)
#        self._connected = True
#
#    def open(self) -> None:
#        """
#        SNMP is stateless, so nothing to open.
#        """
#        self._connected = True
#
#    def close(self) -> None:
#        """
#        SNMP is stateless, so closing is just a flag.
#        """
#        self._connected = False
#
#    def write(self, command: str | tuple[str, int]) -> None:
#        """
#        Send a SET command to the SNMP device.
#
#        Args:
#            command (str | tuple[str, int]): SNMP OID string, or a (oid, value) pair.
#
#        Raises:
#            TypeError: If command is not a valid SNMP SET format.
#        """
#        if isinstance(command, tuple) and len(command) == 2:
#            oid, value = command
#            self.handler.set(oid, value)
#        else:
#            raise TypeError("SNMP write() expects a (oid, int) tuple.")
#
#    def read(self) -> str:
#        """
#        Unsupported for SNMP — raises NotImplementedError.
#
#        Raises:
#            NotImplementedError: SNMP reads require a specific OID.
#        """
#        raise NotImplementedError("SNMP read requires a specific OID. Use `query(oid)` instead.")
#
#    def query(self, oid: str) -> str:
#        """
#        Send a GET command to the SNMP device.
#
#        Args:
#            oid (str): OID string to query.
#
#        Returns:
#            str: The response from the SNMP agent.
#        """
#        return self.handler.get(oid)
#
#    def is_connected(self) -> bool:
#        """
#        Always returns True if adapter is flagged as connected.
#        """
#        return self._connected
#    
#    def flush(self) -> None:
#        """
#        Flush the communication buffer (not applicable for SNMP).
#
#        Raises:
#            NotImplementedError: SNMP is stateless and does not support flush.
#        """
#        raise NotImplementedError("SNMP does not support flushing communication buffers.")
#
#    def __enter__(self) -> "SnmpAdapter":
#        """
#        Enter the runtime context for SNMP communication.
#
#        Returns:
#            SnmpAdapter: The adapter instance.
#        """
#        self.open()
#        return self
#
#    def __exit__(
#        self,
#        exc_type: Optional[Type[BaseException]],
#        exc_val: Optional[BaseException],
#        exc_tb: Optional[object],
#    ) -> None:
#        """
#        Exit the runtime context and perform cleanup.
#
#        Args:
#            exc_type: Exception type, if raised.
#            exc_val: Exception value, if raised.
#            exc_tb: Exception traceback, if raised.
#        """
#        self.close()
#
#    def __str__(self) -> str:
#        """
#        Return a string representation of the SnmpAdapter.
#
#        Returns:
#            str: String representation of the underlying SNMP handler.
#        """
#        return f"<SnmpAdapter to {self.handler._snmpHandler__ip}>"
#
#    def __del__(self) -> None:
#        """
#        Destructor to ensure SNMP handler is flagged closed when adapter is deleted.
#        """
#        if hasattr(self, 'handler') and self.handler:
#            self.close()
#