# src/LumInstruments/comms/connection_type.py

from enum import Enum

class ConnectionType(str, Enum):
    """
    Canonical types of instrument communication interfaces.

    Use these throughout driver logic, configuration, and factories to ensure
    consistent handling of supported connection types.
    """
    LXI: str = "lxi"
    GPIB: str = "gpib"
    USB: str = "usb"
    SERIAL: str = "serial"
    TELNET: str = "telnet"
    SSH: str = "ssh"
    SIMULATION: str = "sim"
    NULL: str = "null"


CONNECTION_ALIASES: dict[str, ConnectionType] = {
    "tcpip": ConnectionType.LXI,
    "tcp": ConnectionType.LXI,
    "ethernet": ConnectionType.LXI,
    "lan": ConnectionType.LXI,
    "socket": ConnectionType.LXI,

    "gpib0": ConnectionType.GPIB,    

    "com": ConnectionType.SERIAL,
    "serialport": ConnectionType.SERIAL,

    "simulate": ConnectionType.SIMULATION,
    "simulated": ConnectionType.SIMULATION,
    "sim": ConnectionType.SIMULATION,

    "noop": ConnectionType.NULL,
    "null": ConnectionType.NULL,
    "none": ConnectionType.NULL,
}


def resolve_connection_type(name: str) -> ConnectionType:
    """
    Resolve an input string (e.g. from config or CLI) to a ConnectionType enum.

    Args:
        name (str): Input string representing a connection type or alias.

    Returns:
        ConnectionType: Matching enum value for the given name or alias.

    Raises:
        ValueError: If the name cannot be resolved to a supported ConnectionType.
    """
    key: str = name.lower()
    if key in ConnectionType._value2member_map_:
        return ConnectionType(key)
    if key in CONNECTION_ALIASES:
        return CONNECTION_ALIASES[key]
    raise ValueError(f"Unsupported connection type: '{name}'")
