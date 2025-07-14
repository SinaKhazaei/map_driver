from typing import Optional
from LumInstruments.instruments.power_meter.power_meter_logging_base import LoggingPowerMeterBase
from LumInstruments.instruments.map.chassis_interface import MapChassisInterface
from LumInstruments.instruments.map.cassette_comm import CassetteCommAdapter


class MapPowerMeter(LoggingPowerMeterBase):
    """
    Driver for Viavi MAP Series Optical Power Meters.

    Wraps CassetteCommAdapter and provides SCPI abstraction for:
    - power/wavelength configuration
    - unit switching (dBm/W)
    - min/max value tracking
    - fast logging
    """

    def __init__(
        self,
        chassis: MapChassisInterface,
        slot: int,
        device: int = 1,
        ip_prefix: str = "",
        auto_open: bool = True,
        **kwargs
    ) -> None:
        """
        Initialize the MAP Power Meter.

        Args:
            chassis (MapChassisInterface): Connected chassis instance.
            slot (int): Slot number of the power meter cassette.
            device (int): Device index within the cassette (1-based).
            ip_prefix (str): Optional IP prefix for TCP address resolution (e.g., '192.168.0.10:').
            auto_open (bool): Whether to open the cassette connection immediately.
            **kwargs: Extra parameters passed to CassetteCommAdapter.
        """
        self.chassis = chassis
        self.slot = slot
        self.device = device

        port = self.chassis.get_cassette_port(slot)
        address = f"{ip_prefix}{port}"

        self.comm = CassetteCommAdapter(
            "tcp",
            address=address,
            slot=slot,
            device=device,
            auto_open=auto_open,
            **kwargs
        )

    def initialize(self) -> None:
        """
        Clear cassette and chassis status and check readiness.
        """
        self.chassis.check_busy(self.slot)
        self.comm.initialize()
        self.comm.check_errors()

    def populate_instrument_data(self) -> dict:
        return self.comm.populate_instrument_data()
