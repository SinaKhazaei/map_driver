# src/lum_instruments/instruments/viavi/map/chassis_interface.py

from typing import Dict, Optional
from LumInstruments.core.instrument_base import InstrumentBase
from LumInstruments.comms.comm_interface import CommInterface
from LumInstruments.core import InstrumentError
import time


class MapChassisInterface(InstrumentBase):
    """
    Represents a Viavi MAP chassis controller (typically TCP port 8100).

    Provides slot-to-port resolution, chassis reset, busy check, and error polling.
    Inherits from InstrumentBase for uniform handling.
    """

    _layout_cache: Optional[Dict[int, int]]

    def __init__(
        self,
        ip_or_comm: str | CommInterface,
        address: Optional[str] = None,
        auto_open: bool = True,
        **kwargs
    ) -> None:
        """
        Initialize the MAP chassis interface.

        Args:
            ip_or_comm (str | CommInterface): IP address string or CommInterface instance.
            address (Optional[str]): Optional address string.
            auto_open (bool): Whether to open the connection on init. Defaults to True.
            **kwargs: Extra parameters forwarded to InstrumentBase.
        """
        super().__init__(interface_or_comm=ip_or_comm, address=address, auto_open=auto_open, **kwargs)
        self._layout_cache: Optional[Dict[int, int]] = None

    def get_slot_layout(self, use_cache: bool = True) -> Dict[int, int]:
        """
        Return mapping of slot -> TCP port from chassis layout query (SYST:LAY:PORT?).

        Args:
            use_cache (bool): If True, use cached layout if available. Defaults to True.

        Returns:
            Dict[int, int]: Mapping of slot number to TCP port.
        """
        if use_cache and self._layout_cache is not None:
            return self._layout_cache

        self.comm.flush()
        layout_str = self.query("SYST:LAY:PORT?")
        layout_map = self._parse_layout(layout_str)
        self._layout_cache = layout_map
        return layout_map

    def _parse_layout(self, layout_str: str) -> Dict[int, int]:
        """
        Parse SYST:LAY:PORT? response into slot:port mapping.

        Args:
            layout_str (str): Response string from SYST:LAY:PORT?

        Returns:
            Dict[int, int]: Mapping of slot number to TCP port.
        """
        mapping: Dict[int, int] = {}
        tokens = layout_str.strip().split()

        for i, token in enumerate(tokens):
            # Look for tokens like '8007,2', i.e. ending in ',<slot>'
            if ',' in token:
                try:
                    _, slot_str = token.split(',')
                    slot = int(slot_str)
                except ValueError:
                    continue

                # Now try to find the port 2 tokens ahead (like in C# logic)
                port_index = i + 2
                if port_index >= len(tokens):
                    continue

                next_token = tokens[port_index]
                if ',' in next_token:
                    try:
                        port_str, _ = next_token.split(',')
                        port = int(port_str)
                    except ValueError:
                        continue
                else:
                    # Final port might be like '8208'
                    try:
                        port = int(next_token)
                    except ValueError:
                        continue

                mapping[slot] = port

        return mapping

    def get_cassette_port(self, slot: int) -> int:
        """
        Get the TCP port for a given cassette slot.

        Args:
            slot (int): Slot number to look up.

        Returns:
            int: TCP port number for the slot.

        Raises:
            InstrumentError: If slot is not found in layout.
        """
        layout = self.get_slot_layout()
        if slot not in layout:
            raise InstrumentError(f"Slot {slot} not found in layout returned by chassis.")
        return layout[slot]

    def check_busy(self, slot: int, timeout: float = 10.0) -> None:
        """
        Wait until the specified slot reports not busy.

        Args:
            slot (int): Slot number to check.
            timeout (float): Maximum time to wait in seconds. Defaults to 10.0.

        Raises:
            InstrumentError: If timeout expires before slot is ready.
        """
        start = time.time()
        while time.time() - start < timeout:
            status = self.query(f"SYST:CARD:BUSY? 1,{slot}").strip()
            if status == "0":
                return
            time.sleep(0.1)
        raise InstrumentError(f"Slot {slot} still busy after {timeout:.1f} seconds.")

    def check_errors(self, command: Optional[str] = None) -> None:
        """
        Check for chassis-level SCPI errors.

        Args:
            command (Optional[str]): The command that triggered the error check, if any.

        Raises:
            InstrumentError: If a non-zero error code is returned.
            InstrumentError: If the error response is malformed.
        """
        self.send("SYST:ERR?")
        response = self.receive().strip()

        if not response:
            time.sleep(0.1)
            response = self.receive().strip()

        try:
            code_str, *desc = response.split(",")
            code = int(code_str.strip())
        except ValueError:
            raise InstrumentError(f"Unexpected error format: {response}")

        if code != 0:
            desc_str = desc[0].strip() if desc else "No description"
            raise InstrumentError(f"Chassis error {code}: {desc_str} (command={command})")

    def reset(self) -> None:
        """
        Issue *CLS and *RST to the chassis.
        """
        self.send("*CLS")
        self.send("*RST")

    def initialize(self) -> None:
        """
        Initialize the chassis to a known state (clears error queue).
        """
        self.reset()

    def populate_instrument_data(self) -> Dict[str, str]:
        """
        Return metadata from the chassis (*IDN? and layout).

        Returns:
            Dict[str, str]: Instrument metadata including manufacturer, model, serial, firmware.
        """
        idn = self.query("*IDN?").strip()
        parts = idn.split(",")
        return {
            "Manufacturer": parts[0] if len(parts) > 0 else "",
            "Model": parts[1] if len(parts) > 1 else "",
            "Serial": parts[2] if len(parts) > 2 else "",
            "Firmware": parts[3] if len(parts) > 3 else "",
        }
    
    def send_scpi(self, command: str, clear_status: bool = True) -> None:
        """
        Send a SCPI command to the cassette.

        Args:
            command (str): The SCPI command string to send.
            clear_status (bool): If True, flush and clear status before sending. Defaults to True.
        """
        if clear_status:
            self.comm.flush()
        self.send(command)
        
    def send_with_opc(self, command: str, clear_status: bool = True, timeout_sec: float = 10.0) -> None:
        """
        Send a command and wait for completion (OPC), checking for busy state and errors.

        Args:
            command (str): The SCPI command to send.
            clear_status (bool): If True, flush and clear status before sending. Defaults to True.
            timeout_sec (float): Timeout in seconds for busy polling. Defaults to 10.0.
        """
        if clear_status:
            self.send_scpi("*CLS", clear_status=True)

        self.check_busy(timeout_sec)
        self.send_scpi(command, clear_status=True)
        self.check_busy(timeout_sec)
        self.check_errors()
