## src/lum_instruments/instruments/powerbar/cyberpower_bar.py

import time
from typing import Optional, Union, Any
from LumInstruments.instruments.power_bar.power_bar_base import PowerBarBase
from LumInstruments.comms.comm_interface import CommInterface


class CyberPowerBar(PowerBarBase):
    """
    Driver for CyberPower CSW-style Power Distribution Units (PDUs) using SNMP communication.
    
    This class implements SNMP-based control for CyberPower PDUs that use a 3-step confirmation
    protocol with bitmask outlet selection. The protocol involves:
    1. Selecting the target outlet using a bitmask
    2. Sending the on/off command
    3. Confirming the action
    
    The PDU status is queried using binary response format where each bit represents
    an outlet's power state.
    
    Attributes:
        _choose_outlet_oid (str): SNMP OID for selecting outlets via bitmask
        _on_off_oid (str): SNMP OID for sending power commands
        _confirm_oid (str): SNMP OID for confirming actions
        _status_query_oid (str): SNMP OID for querying outlet status
        _ON_COMMAND (int): Command value to turn outlets on (4)
        _OFF_COMMAND (int): Command value to turn outlets off (3)
    
    Example:
        >>> # Connect to PDU via SNMP
        >>> pdu = CyberPowerBar("snmp", "192.168.1.100")
        >>> 
        >>> # Check if outlet 3 is on
        >>> if pdu.is_outlet_on(3):
        ...     print("Outlet 3 is powered on")
        >>> 
        >>> # Turn off outlet 5
        >>> pdu.outlet_off(5)
        >>> 
        >>> # Power cycle outlet 1 with default 10s delay
        >>> pdu.outlet_power_cycle(1)
    """

    # SNMP OIDs for CyberPower CSW-style PDUs
    _choose_outlet_oid: str = ".1.3.6.1.4.1.3808.1.1.2.2.3.1.2"
    _on_off_oid: str = ".1.3.6.1.4.1.3808.1.1.2.2.3.1.3"
    _confirm_oid: str = ".1.3.6.1.4.1.3808.1.1.2.2.3.1.1"
    _status_query_oid: str = ".1.3.6.1.4.1.3808.1.1.2.2.2.1.3"
    
    # Command constants for power control
    _ON_COMMAND: int = 4
    _OFF_COMMAND: int = 3

    def __init__(
        self,
        interface_or_comm: Union[str, CommInterface],
        address: Optional[str] = None,
        auto_open: bool = True,
        **kwargs: Any
    ) -> None:
        """
        Initialize the CyberPower PDU controller.
        
        Args:
            interface_or_comm: Either a string specifying the communication interface type
                             (e.g., "snmp") or a pre-configured CommInterface instance.
            address: The network address of the PDU (e.g., "192.168.1.100" for SNMP).
                    Required for most interface types except when using a pre-configured
                    CommInterface.
            auto_open: If True, automatically opens the connection during initialization.
                      If False, the connection must be opened manually via open().
            **kwargs: Additional keyword arguments:
                - power_cycle_delay_s (float): Delay in seconds between off and on during
                  power cycling. Defaults to 10 seconds.
                - Other parameters are passed to the parent InstrumentBase class.
        
        Raises:
            ConnectionError: If auto_open is True and the connection cannot be established.
            ValueError: If required parameters are missing or invalid.
        
        Example:
            >>> # Basic initialization with SNMP
            >>> pdu = CyberPowerBar("snmp", "192.168.1.100")
            >>> 
            >>> # Custom power cycle delay
            >>> pdu = CyberPowerBar("snmp", "192.168.1.100", power_cycle_delay_s=5.0)
            >>> 
            >>> # Manual connection control
            >>> pdu = CyberPowerBar("snmp", "192.168.1.100", auto_open=False)
            >>> pdu.open()
        """
        super().__init__(interface_or_comm, address, auto_open, **kwargs)
        self._num_outlets: int = 8
        self._power_cycle_delay_s: float = kwargs.get("power_cycle_delay_s", 10.0)

    @property
    def number_of_outlets(self) -> int:
        """
        Get the total number of controllable outlets on this PDU.
        
        CyberPower CSW-style PDUs typically have 8 controllable outlets.
        
        Returns:
            The number of outlets available for control (8 for this model).
        
        Example:
            >>> pdu = CyberPowerBar("snmp", "192.168.1.100")
            >>> print(f"This PDU has {pdu.number_of_outlets} outlets")
            This PDU has 8 outlets
        """
        return self._num_outlets

    def is_outlet_on(self, outlet: int) -> bool:
        """
        Check if the specified outlet is currently powered on.
        
        This method queries the PDU's status register, which returns a binary string
        where each bit represents the power state of an outlet. The response is
        converted to an integer and bitwise operations are used to check the
        specific outlet's state.
        
        Args:
            outlet: The 1-based outlet number to check (1-8 for this PDU).
        
        Returns:
            True if the outlet is powered on, False if powered off.
        
        Raises:
            ValueError: If the outlet number is not between 1 and number_of_outlets.
            RuntimeError: If the PDU returns an unexpected response format.
            ConnectionError: If communication with the PDU fails.
        
        Example:
            >>> pdu = CyberPowerBar("snmp", "192.168.1.100")
            >>> if pdu.is_outlet_on(3):
            ...     print("Outlet 3 is currently on")
            ... else:
            ...     print("Outlet 3 is currently off")
        """
        self.validate_outlet(outlet)
        outlet_mask: int = self._outlet_to_mask(outlet)

        response: str = self.query(self._status_query_oid)
        
        s = response
        if isinstance(s, (bytes, bytearray)):
            s = s.decode("ascii", errors="ignore")
        else:
            s = str(s)
        s = s.strip()

        if s.startswith("b'") and s.endswith("'"):
            s = s[2:-1]

        try:
            if s and all(ch in "01" for ch in s):
                value = int(s, 2)
            else:
                value = int(s, 10)
        except Exception:
            raise RuntimeError(f"Unexpected response to status query: {response}")

        return (value & outlet_mask) != 0

    def outlet_on(self, outlet: int) -> None:
        """
        Turn on power to the specified outlet.
        
        This method uses the 3-step SNMP command sequence required by CyberPower PDUs:
        1. Select the outlet using a bitmask
        2. Send the "on" command
        3. Confirm the action
        
        Args:
            outlet: The 1-based outlet number to turn on (1-8 for this PDU).
        
        Raises:
            ValueError: If the outlet number is not between 1 and number_of_outlets.
            ConnectionError: If communication with the PDU fails.
            RuntimeError: If the PDU rejects the command.
        
        Example:
            >>> pdu = CyberPowerBar("snmp", "192.168.1.100")
            >>> pdu.outlet_on(5)  # Turn on outlet 5
            >>> print(f"Outlet 5 is now {'on' if pdu.is_outlet_on(5) else 'off'}")
        """
        self._command_confirm_send(self._outlet_to_mask(outlet), self._ON_COMMAND)

    def outlet_off(self, outlet: int) -> None:
        """
        Turn off power to the specified outlet.
        
        This method uses the 3-step SNMP command sequence required by CyberPower PDUs:
        1. Select the outlet using a bitmask
        2. Send the "off" command
        3. Confirm the action
        
        Args:
            outlet: The 1-based outlet number to turn off (1-8 for this PDU).
        
        Raises:
            ValueError: If the outlet number is not between 1 and number_of_outlets.
            ConnectionError: If communication with the PDU fails.
            RuntimeError: If the PDU rejects the command.
        
        Example:
            >>> pdu = CyberPowerBar("snmp", "192.168.1.100")
            >>> pdu.outlet_off(2)  # Turn off outlet 2
            >>> print(f"Outlet 2 is now {'on' if pdu.is_outlet_on(2) else 'off'}")
        """
        self._command_confirm_send(self._outlet_to_mask(outlet), self._OFF_COMMAND)

    def outlet_power_cycle(self, outlet: int) -> None:
        """
        Power cycle the specified outlet (turn off, wait, then turn on).
        
        This method performs a complete power cycle by:
        1. Turning the outlet off
        2. Waiting for the configured delay period
        3. Turning the outlet back on
        4. Waiting for the delay period again to allow equipment to stabilize
        
        The delay duration is controlled by the power_cycle_delay_s parameter
        passed during initialization (defaults to 10 seconds).
        
        Args:
            outlet: The 1-based outlet number to power cycle (1-8 for this PDU).
        
        Raises:
            ValueError: If the outlet number is not between 1 and number_of_outlets.
            ConnectionError: If communication with the PDU fails during any step.
            RuntimeError: If the PDU rejects any command in the sequence.
        
        Example:
            >>> pdu = CyberPowerBar("snmp", "192.168.1.100", power_cycle_delay_s=5.0)
            >>> pdu.outlet_power_cycle(1)  # Power cycle outlet 1 with 5s delays
            >>> # This will take ~10 seconds total (5s off + 5s stabilization)
        """
        self.outlet_off(outlet)
        time.sleep(self._power_cycle_delay_s)
        self.outlet_on(outlet)
        time.sleep(self._power_cycle_delay_s)

    def _command_confirm_send(self, outlet_mask: int, command: int) -> None:
        """
        Execute the 3-step SNMP command sequence to control outlet power state.
        
        CyberPower CSW-style PDUs require a specific 3-step protocol for changing
        outlet states:
        1. Select the target outlet(s) using a bitmask via the choose_outlet_oid
        2. Send the power command (on/off) via the on_off_oid
        3. Confirm the action via the confirm_oid
        
        This sequence ensures that power changes are intentional and reduces the
        risk of accidental outlet state changes.
        
        Args:
            outlet_mask: Binary mask identifying the target outlet (2^(outlet-1)).
                        For example, outlet 1 = 1, outlet 2 = 2, outlet 3 = 4, etc.
            command: The power command to execute:
                    - 3 (_OFF_COMMAND): Turn outlet off
                    - 4 (_ON_COMMAND): Turn outlet on
        
        Raises:
            ConnectionError: If any SNMP command in the sequence fails.
            RuntimeError: If the PDU rejects any command.
        
        Note:
            This is an internal method and should not be called directly.
            Use outlet_on() or outlet_off() instead.
        """
        self.send((self._choose_outlet_oid, outlet_mask))

        self.send((self._on_off_oid, command))

        self.send((self._confirm_oid, 1))

    def _outlet_to_mask(self, outlet: int) -> int:
        """
        Convert a 1-based outlet number to its corresponding bitmask.
        
        CyberPower PDUs use bitmasks to identify outlets in SNMP commands.
        Each outlet corresponds to a specific bit position:
        - Outlet 1 → bit 0 → mask 1 (2^0)
        - Outlet 2 → bit 1 → mask 2 (2^1)
        - Outlet 3 → bit 2 → mask 4 (2^2)
        - ...
        - Outlet N → bit (N-1) → mask 2^(N-1)
        
        Args:
            outlet: The 1-based outlet number to convert (1-8 for this PDU).
        
        Returns:
            The bitmask value corresponding to the outlet (2^(outlet-1)).
        
        Raises:
            ValueError: If the outlet number is not between 1 and number_of_outlets.
        
        Example:
            >>> pdu = CyberPowerBar("snmp", "192.168.1.100")
            >>> mask = pdu._outlet_to_mask(3)  # Returns 4 (binary: 100)
            >>> mask = pdu._outlet_to_mask(1)  # Returns 1 (binary: 001)
            >>> mask = pdu._outlet_to_mask(8)  # Returns 128 (binary: 10000000)
        
        Note:
            This is an internal method used by outlet control functions.
        """
        self.validate_outlet(outlet)
        return 1 << (outlet - 1)
    
    def initialize(self) -> None:
        """
        Initialize the CyberPowerBar by verifying communication and outlet status.

        This method checks if the PDU is reachable and responsive by querying
        the power state of the first outlet. If the device fails to respond or
        returns invalid data, a ConnectionError is raised.

        Raises:
            ConnectionError: If the SNMP query fails or the outlet state cannot be determined.
        """
        if not self.is_connected():
            self.open()

        try:
            _ = self.is_outlet_on(1)
        except Exception as e:
            raise ConnectionError(f"Failed to communicate with CyberPower PDU: {e}")
    
    def populate_instrument_data(self) -> dict[str, str]:
        """
        Gather and return basic metadata from the CyberPower PDU.

        This method returns key metadata attributes for diagnostics and identification.
        It includes static fields like vendor and model, as well as the number of
        controllable outlets and the interface type. It also attempts to read
        the raw outlet status response to include in the report.

        Returns:
            dict[str, str]: Instrument metadata such as vendor, model, interface,
                            number of outlets, and raw outlet status.

        Notes:
            The 'status_raw' field is useful for debugging, especially when the
            outlet status query may return unexpected values.
        """
        metadata: dict[str, str] = {
            "vendor": "CyberPower",
            "model": "CSW-PDU",
            "interface": self.connection_type,
            "num_outlets": str(self._num_outlets)
        }

        try:
            response = self.query(self._status_query_oid)
            metadata["status_raw"] = response.strip()
        except Exception as e:
            metadata["status_raw"] = f"Error: {e}"

        return metadata
