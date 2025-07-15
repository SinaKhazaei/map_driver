from typing import Optional, List, Tuple, Dict
from time import sleep
import struct
from LumInstruments.instruments.map.cassette_comm import CassetteCommAdapter
from LumInstruments.instruments.power_meter.power_meter_logging_base import LoggingPowerMeterBase
from LumInstruments.instruments.map.chassis_interface import MapChassisInterface


class MAPPowerMeter(LoggingPowerMeterBase):
    """
    Driver for Viavi MAP Cassette Optical Power Meter.
    """

    def __init__(self, interface_or_comm: str, address: str, slot: int, device: int = 1, timeout_sec: int = 5, **kwargs):
        chassis = MapChassisInterface(interface_or_comm, address, auto_open=True)
        self.chassis = chassis
        port = chassis.get_cassette_port(slot)

        ip_only = address.split(":")[0]
        cassette_address = f"{ip_only}:{port}"
        cassette = CassetteCommAdapter(interface_or_comm, cassette_address, slot=slot, device=device, auto_open=True)
        self.cassette = cassette
        self.slot = slot
        self.device = device
        self.timeout = timeout_sec

        self._power_unit = "dBm"
        self._wavelength_limits = (1200.0, 1650.0)
        self._integration_limits = (0.1, 5000.0)
        self._logging_points = 100000
        self._last_log_config: Dict[str, any] = {}

        super().__init__(interface_or_comm, cassette_address, auto_open=False, **kwargs)

    def initialize(self) -> None:
        self.cassette.comm.flush()
        self.clear_cached_state()
        status = int(self.cassette.query_scpi(":TEST?"))
        if status != 0:
            raise RuntimeError(f"MAPPowerMeter failed self-test with status code: {status}")

    def clear_cached_state(self) -> None:
        pass

    def populate_instrument_data(self) -> Dict[str, str]:
        return self.cassette.populate_instrument_data()

    def send(self, command: str) -> None:
        self.cassette.send_with_opc(command, timeout_sec=self.timeout)

    def receive(self) -> str:
        return self.cassette.receive()

    def query(self, command: str) -> str:
        return self.cassette.query(command)

    def measure_power(self) -> float:
        resp = self.cassette.query_scpi_opc(f":READ:POW? {self.device}")
        if "--" in resp:
            return float("-inf")
        elif "++" in resp:
            return float("inf")
        try:
            return float(resp)
        except ValueError:
            raise RuntimeError(f"Invalid response from instrument: '{resp}'")

    def zero(self) -> None:
        self.cassette.send_with_opc(f":SENS:POW:DARK {self.device}", timeout_sec=15.0)

    def set_wavelength(self, wavelength_nm: float) -> None:
        self.cassette.send_with_opc(f":SENS:POW:WAV {self.device},{wavelength_nm:.2f}")

    def get_wavelength(self) -> float:
        return float(self.cassette.query_scpi_opc(f":SENS:POW:WAV? {self.device}"))

    def set_integration_time(self, time_ms: float) -> None:
        self.cassette.send_with_opc(f":SENS:POW:ATIM {self.device},{time_ms:.2f}")

    def get_integration_time(self) -> float:
        return float(self.cassette.query_scpi_opc(f":SENS:POW:ATIM? {self.device}"))

    def set_range(self, auto: bool = True, manual_range: Optional[str] = None) -> None:
        if auto:
            self.cassette.send_with_opc(f":SENS:POW:RANG:AUTO {self.device},1")
        elif manual_range:
            self.cassette.send_with_opc(f":SENS:POW:RANG {self.device},{manual_range}")

    def get_range(self) -> str:
        return self.cassette.query_scpi_opc(f":SENS:POW:RANG? {self.device}")

    def min_max_on(self) -> None:
        self.reset_min_max()

    def min_max_off(self) -> None:
        pass

    def get_min_max_power(self) -> Tuple[float, float]:
        """
        Fetch the minimum and maximum logged power values from the instrument,
        interpreting special values for under/over range.

        Returns:
            Tuple[float, float]: (min_power, max_power)
        """
        resp = self.cassette.query_scpi_opc(f":FETC:POW:LIM? {self.device}")
        parts = resp.strip().split(",")
        if len(parts) < 2:
            raise ValueError(f"Invalid response from instrument: '{resp}'")

        def parse_power(value: str) -> float:
            if "--" in value:
                return -999.0  # UnderRange placeholder
            elif "++" in value:
                return 999.0  # OverRange placeholder
            try:
                return float(value)
            except ValueError:
                return float("nan")

        min_dBm = parse_power(parts[0])
        max_dBm = parse_power(parts[1])

        # Optional: convert to different units if needed (currently assumes dBm)
        # If you later support W or uW, plug in a conversion helper here
        return min_dBm, max_dBm

    def reset_min_max(self) -> None:
        self.cassette.send_with_opc(f":FETC:POW:LIM:RES {self.device}")

    @property
    def integration_time_control_settings(self) -> dict:
        return {"min": self._integration_limits[0], "max": self._integration_limits[1], "resolution": 0.1, "units": "ms"}

    @property
    def wavelength_control_settings(self) -> dict:
        return {"min": self._wavelength_limits[0], "max": self._wavelength_limits[1], "resolution": 0.01, "units": "nm"}

    @property
    def power_units(self) -> str:
        return self._power_unit

    @property
    def maximum_logging_points(self) -> int:
        return self._logging_points

    def configure_logging(self, number_of_points: int, interval_ms: float, detectors: str = "", max_power: float = 20.0) -> None:
        self._last_log_config = dict(number_of_points=number_of_points, interval_ms=interval_ms)
        self.set_integration_time(interval_ms)
        self.chassis.send_with_opc(f":SENS:LOG:ENAB 1,{self.slot},{self.device}")
        self.chassis.send_with_opc(f":SENS:LOG:SAMP 1,{self.slot},{number_of_points}")
        self.chassis.send_with_opc(f":SENS:LOG:PER 1,{self.slot},{interval_ms:.6f}")

    def start_logging(self, number_of_points: int, interval_ms: float, max_power: float = 20.0) -> None:
        self.configure_logging(number_of_points, interval_ms, str(self.device), max_power)
        self.start_logging_fast()

    def start_logging_fast(self) -> None:
        self.chassis.send_with_opc(f":SENS:LOG:STAT 1,{self.slot},START")

    def start_logging_for_duration(self, total_time_ms: float, max_power: float = 20.0) -> None:
        interval = 1.0
        points = int(total_time_ms / interval)
        self.start_logging(points, interval, max_power)

    def get_logging_data(self, number_of_points: Optional[int] = None, interval_ms: float = 1.0) -> List[float]:
        if number_of_points is None:
            number_of_points = int(self.chassis.query_scpi(f":SENS:LOG:POIN? 1,{self.slot},{self.device}"))
        self.chassis.send_scpi(f":SENS:LOG:DATA? 1,{self.slot},{self.device},0,{number_of_points}")
        raw = self.chassis.receive_bytes()
        return list(struct.unpack(f"<{number_of_points}f", raw))

    def get_logging_data_for_duration(self, total_time_ms: float) -> List[float]:
        self.start_logging_for_duration(total_time_ms)
        sleep(total_time_ms / 1000.0 + 0.1)
        return self.get_logging_data()
