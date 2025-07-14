from typing import Dict
from LumInstruments.instruments.map.chassis_interface import MapChassisInterface
from LumInstruments.instruments.map.cassette_comm import CassetteCommAdapter
from LumInstruments.instruments.laser.tunable_laser_base import TunableLaserBase


class MAPTunableLaser(TunableLaserBase):
    """
    Driver for Viavi MAP Cassette Tunable Laser.
    """

    def __init__(self, interface_or_comm: str, address: str, slot: int, device: int = 1, **kwargs):
        # Step 1: resolve port using chassis connection
        chassis = MapChassisInterface(interface_or_comm, address, auto_open=True)
        port = chassis.get_cassette_port(slot)
        chassis.dispose()

        # Step 2: form cassette address and open cassette communication
        ip_only = address.split(":")[0]
        cassette_address = f"{ip_only}:{port}"
        cassette = CassetteCommAdapter(interface_or_comm, cassette_address, slot=slot, device=device, auto_open=True)
        self.cassette = cassette
        self.slot = slot
        self.device = device

        # Step 3: initialize base class with cassette comm
        super().__init__(interface_or_comm, cassette_address, auto_open=False, **kwargs)

        self._power_dBm = float('nan')
        self._wavelength_nm = float('nan')
        self._frequency_THz = float('nan')
        self._limits = self._parse_conf()

    def _parse_conf(self) -> Dict[str, Dict[str, float]]:
        """
        Parses the cassette's :CONF? response and returns limits for power, wavelength, and frequency.
        """
        conf = self.cassette.query_scpi(":CONF?").strip()
        device_configs = conf.split(",")
        if self.device - 1 >= len(device_configs):
            raise ValueError(f"Device index {self.device} out of range in cassette configuration")

        fields = device_configs[self.device - 1].split()
        if len(fields) < 8:
            raise ValueError("Unexpected format in cassette configuration")

        return {
            "wavelength": {
                "min": float(fields[4]),
                "max": float(fields[5]),
                "resolution": 0.001
            },
            "frequency": {
                "min": float(fields[6]),
                "max": float(fields[7]),
                "resolution": 0.001
            },
            "power": {
                "min": float(fields[2]),
                "max": float(fields[3]),
                "resolution": 0.001
            }
        }

    @property
    def power_control_settings(self) -> Dict[str, float]:
        return self._limits["power"]

    @property
    def wavelength_control_settings(self) -> Dict[str, float]:
        return self._limits["wavelength"]

    @property
    def frequency_control_settings(self) -> Dict[str, float]:
        return self._limits["frequency"]

    def set_power(self, power_dBm: float) -> None:
        limits = self._limits["power"]
        if not limits["min"] <= power_dBm <= limits["max"]:
            raise ValueError(f"Power {power_dBm} dBm out of range")

        self.cassette.send_with_opc(f"SOUR:POW {self.device},{power_dBm:.3f}")
        self._power_dBm = power_dBm

    def get_power(self) -> float:
        value = float(self.cassette.query_scpi(f"SOUR:POW? {self.device}"))
        self._power_dBm = value
        return value

    def set_wavelength(self, wavelength_nm: float) -> None:
        limits = self._limits["wavelength"]
        if not limits["min"] <= wavelength_nm <= limits["max"]:
            raise ValueError(f"Wavelength {wavelength_nm} nm out of range")

        self.cassette.send_with_opc(f"SOUR:WAV {self.device},{wavelength_nm:.3f}")
        self._wavelength_nm = wavelength_nm

    def get_wavelength(self) -> float:
        value = float(self.cassette.query_scpi(f"SOUR:WAV? {self.device}"))
        self._wavelength_nm = value
        return value

    def set_frequency(self, frequency_THz: float) -> None:
        limits = self._limits["frequency"]
        if not limits["min"] <= frequency_THz <= limits["max"]:
            raise ValueError(f"Frequency {frequency_THz} THz out of range")

        self.cassette.send_with_opc(f"SOUR:FREQ {self.device},{frequency_THz:.3f}")
        self._frequency_THz = frequency_THz

    def get_frequency(self) -> float:
        value = float(self.cassette.query_scpi(f"SOUR:FREQ? {self.device}"))
        self._frequency_THz = value
        return value

    def output_on(self) -> None:
        state = self.cassette.query_scpi(f"SOUR:STAT? {self.device}")
        if state.strip() != "1":
            self.cassette.send_with_opc(f"SOUR:STAT {self.device},1")

    def output_off(self) -> None:
        self.cassette.send_with_opc(f"SOUR:STAT {self.device},0")

    def is_output_on(self) -> bool:
        return self.cassette.query_scpi(f"SOUR:STAT? {self.device}").strip() == "1"
    def initialize(self):
        return super().initialize()
    def populate_instrument_data(self):
        return super().populate_instrument_data()
