# src/lum_instruments/instruments/viavi/map/cassette_comm.py

from typing import Optional, Dict
import time

from LumInstruments.core.instrument_base import InstrumentBase
from LumInstruments.core import InstrumentError


class CassetteCommAdapter(InstrumentBase):
    """
    Represents a MAP cassette connection via TCP.

    Inherits from InstrumentBase and provides additional SCPI utilities:
      - busy polling
      - device-specific error checking
      - binary block receive
    """

    slot: int
    device: int

    def __init__(
        self,
        interface_or_comm: str,
        address: Optional[str] = None,
        slot: int = 1,
        device: int = 1,
        auto_open: bool = True,
        **kwargs
    ) -> None:
        """
        Initialize the cassette communication adapter.

        Args:
            interface_or_comm (str): e.g. "tcp" or CommInterface instance
            address (Optional[str]): e.g. "192.168.0.10:4002"
            slot (int): Slot number of this cassette
            device (int): Device index (1-based)
            auto_open (bool): Open connection immediately
            **kwargs: Extra parameters forwarded to InstrumentBase
        """
        super().__init__(interface_or_comm, address, auto_open, **kwargs)
        self.slot: int = slot
        self.device: int = device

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

    def query_scpi(self, command: str, clear_status: bool = True) -> str:
        """
        Send a SCPI query and return the response.

        Args:
            command (str): The SCPI query command string.

        Returns:
            str: The response from the cassette.
        """
        self.send_scpi("*CLS", clear_status)
        return self.query(command)
    
    def query_scpi_opc(
        self,
        command: str,
        check_busy_before: bool = False,
        check_busy_after: bool = False,
        timeout: float = 10.0
    ) -> str:
        """
        Send a SCPI query with optional busy polling and error checking.
        
        Args:
            command (str): The SCPI command string to query.
            check_busy_before (bool): Whether to call `check_busy()` before sending the query.
            check_busy_after (bool): Whether to call `check_busy()` after receiving the response.
            timeout (float): Timeout in seconds for busy polling and receive. Defaults to 10.0.

        Returns:
            str: The response string returned from the instrument.
        """            
        self.send_scpi("*CLS", clear_status=True)

        if check_busy_before:
            self.check_busy(timeout)

        self.send_scpi(command, clear_status=False)
        response = self.receive().strip()

        if check_busy_after:
            self.check_busy(timeout)

        if "SYS" in command.upper():
            self.check_for_chassis_errors()
        else:
            self.check_errors()

        return response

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

    def check_busy(self, timeout: float = 10.0) -> None:
        """
        Wait until the cassette is not busy, or raise a timeout error.

        Args:
            timeout (float): Maximum time to wait in seconds. Defaults to 10.0.

        Raises:
            InstrumentError: If the cassette remains busy after the timeout.
        """
        start = time.time()
        while time.time() - start < timeout:
            status = self.query_scpi(":BUSY?", clear_status=False).strip()
            if status == "0":
                return
            time.sleep(0.1)
        raise InstrumentError(f"Cassette in slot {self.slot} still busy after {timeout:.1f}s")

    def check_errors(self) -> None:
        """
        Check for cassette-specific device errors via FAULT:DEVICE?.

        Raises:
            InstrumentError: If the response is missing or malformed.
            InstrumentError: If a device error is reported by the cassette.
        """
        response = self.query_scpi(f"FAULT:DEVICE? {self.device}", clear_status=False).strip()
        if not response:
            raise InstrumentError(f"No response to FAULT:DEVICE? {self.device}")

        parts = response.split(",")
        try:
            code = int(parts[0].strip())
        except ValueError:
            raise InstrumentError(f"Invalid response format: '{response}'")

        if code != 0:
            msg = parts[1].strip() if len(parts) > 1 else "Unknown"
            raise InstrumentError(f"Device error {code}: {msg} (slot={self.slot}, device={self.device})")

    def receive_bytes(self, timeout_sec: float = 10.0) -> bytes:
        """
        Receive a binary block from the cassette (e.g., for logged data).

        Args:
            timeout_sec (float): Timeout in seconds for receiving the block. Defaults to 10.0.

        Returns:
            bytes: Received SCPI binary block.

        Raises:
            InstrumentError: If the block header is invalid or incomplete.
            InstrumentError: If the block is not received within the timeout.
        """
        header = self.receive().strip()
        if not header.startswith("#") or len(header) < 2:
            raise InstrumentError(f"Invalid SCPI block header: '{header}'")

        digits = int(header[1])
        length_str = self.receive().strip()
        if len(length_str) < digits:
            raise InstrumentError(f"Incomplete SCPI block length header: '{length_str}'")

        length = int(length_str[:digits])
        buffer = bytearray()
        start_time = time.time()

        while len(buffer) < length:
            if time.time() - start_time > timeout_sec:
                raise InstrumentError(f"Timeout receiving binary block: expected {length} bytes")
            chunk = self.comm.read_raw(length - len(buffer))
            buffer.extend(chunk)

        return bytes(buffer)

    def initialize(self) -> None:
        """
        Default initialization clears status.
        Subclasses may override to implement full reset.
        """
        self.send("*CLS")

    def populate_instrument_data(self) -> Dict[str, str]:
        """
        Return cassette identification info via *IDN? and :INFORMATION? queries.

        Returns:
            Dict[str, str]: Instrument metadata including manufacturer, model, serial, firmware, etc.
        """
        idn = self.query_scpi("*IDN?").strip()
        info = self.query_scpi(":INFORMATION?").strip()
        info_parts = info.split(",")

        return {
            "Manufacturer": "Viavi",
            "Model": info_parts[1] if len(info_parts) > 1 else "",
            "Serial": info_parts[0] if len(info_parts) > 0 else "",
            "Firmware": info_parts[2] if len(info_parts) > 2 else "",
            "HardwareVersion": info_parts[5] if len(info_parts) > 5 else "",
            "AssemblyDate": info_parts[6] if len(info_parts) > 6 else "",
            "IDN": idn,
        }
        
    def check_for_chassis_errors(self, timeout_sec: float = 10.0) -> None:
        """
        Check for chassis-level SCPI errors via SYST:ERR?.

        Args:
            timeout_sec (float): Maximum time to wait for a response.
        """
        self.send_scpi("SYST:ERR?", clear_status=False)
        start_time = time.time()
        while time.time() - start_time < timeout_sec:
            response = self.receive().strip()
            if response:
                break
            time.sleep(0.2)
        else:
            raise InstrumentError("No response to SYST:ERR?")

        parts = response.split(',')
        try:
            code = int(parts[0].strip())
        except ValueError:
            raise InstrumentError(f"Malformed response to SYST:ERR?: '{response}'")

        if code != 0:
            desc = parts[1].strip() if len(parts) > 1 else "Unknown"
        raise InstrumentError(f"SYST:ERR? => {code}: {desc}")
