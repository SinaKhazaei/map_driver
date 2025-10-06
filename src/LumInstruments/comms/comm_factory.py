# src/LumInstruments/comms/comm_factory.py

from typing import Optional
from LumInstruments.comms.comm_interface import CommInterface
from LumInstruments.comms.gpib_adapter import GpibAdapter
from LumInstruments.comms.socket_adapter import TcpSocketAdapter
from LumInstruments.comms.simulated_adapter import SimulatedAdapter
from LumInstruments.comms.snmp_adapter import SnmpAdapter


class CommFactory:
    """
    Factory class for creating communication adapters for various instrument interfaces.

    This class provides a unified method to instantiate the correct adapter based on the
    requested interface type and arguments. Supported interfaces include TCP/IP, GPIB, and
    simulated adapters for testing.
    """

    _alias_map: dict[str, str] = {
        "ethernet": "tcp",
        "lan": "tcp",
        "lxi": "tcp",
        "visa": "gpib",
        "snmpv1": "snmp",
        "snmpv2": "snmp",
    }
    
    @staticmethod
    def create(
        interface: str,
        address: Optional[str] = None,
        **kwargs
    ) -> CommInterface:
        """
        Create a communication adapter based on the interface type.

        Supported interfaces:
            - "tcp": address = "ip:port" or kwargs must include ip and port.
            - "gpib": requires 'gpib_address' in kwargs.
            - "sim": address ignored, kwargs optional.

        Args:
            interface (str): Alias or canonical interface type (e.g., "tcp", "gpib", "sim").
            address (Optional[str]): Address string, format depends on interface (e.g., "ip:port" for TCP).
            **kwargs: Additional parameters such as board_number, ip, port, gpib_address, etc.

        Returns:
            CommInterface: A ready-to-use communication adapter instance.

        Raises:
            ValueError: For unsupported interfaces or invalid arguments.
        """
        key: str = interface.lower()
        resolved: str = CommFactory._alias_map.get(key, key)

        try:
            if resolved == "tcp":
                if isinstance(address, str) and ":" in address:
                    ip, port = address.strip().split(":")
                elif "ip" in kwargs and "port" in kwargs:
                    ip = kwargs.pop("ip")
                    port = kwargs.pop("port")
                else:
                    raise ValueError("TCP requires 'address=\"ip:port\"' or ip/port in kwargs.")
                return TcpSocketAdapter(ip=ip.strip(), port=int(port))

            elif resolved == "gpib":
                gpib_address = kwargs.get("gpib_address")
                if gpib_address is None:
                    raise ValueError("GPIB requires 'gpib_address' in kwargs.")
                board_number = kwargs.get("board_number", 0)
                return GpibAdapter(gpib_address=int(gpib_address), board_number=board_number)
            
            elif resolved == "snmp":
                if not address:
                    raise ValueError("SNMP requires an IP address string.")
                if ":" in address:
                    ip, port = address.strip().split(":")
                    port = int(port)
                else:
                    ip = address
                    port = kwargs.pop("port", 161)
                community = kwargs.pop("community", "private")
                version = kwargs.pop("version", 1)
                return SnmpAdapter(ip=ip.strip(), community=community, port=port, version=version)

            elif resolved == "sim":
                return SimulatedAdapter(**kwargs)

            else:
                raise ValueError(f"Unsupported interface type: '{interface}'")

        except ValueError as ve:
            raise ValueError(str(ve)) from None
