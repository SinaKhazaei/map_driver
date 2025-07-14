# src/lum_instruments/instruments/power/base_power_meter.py

from abc import ABC, abstractmethod
from typing import Optional
from LumInstruments.core.instrument_base import InstrumentBase


class PowerMeterBase(InstrumentBase, ABC):
    """
    Abstract base class for optical power meters.

    Subclasses must implement core measurement and configuration operations.
    This class provides common SCPI utilities (e.g., clear status).
    """

    def __init__(
        self,
        interface_or_comm: str,
        address: Optional[str] = None,
        auto_open: bool = True,
        **kwargs
    ) -> None:
        """
        Initialize the power meter base class.

        Args:
            interface_or_comm (str): Interface type or CommInterface instance.
            address (Optional[str]): Instrument address.
            auto_open (bool): Whether to open the connection on init. Defaults to True.
            **kwargs: Extra parameters forwarded to InstrumentBase.
        """
        super().__init__(interface_or_comm, address, auto_open, **kwargs)

    @abstractmethod
    def measure_power(self) -> float:
        """
        Returns the current power measurement in configured units (e.g., dBm or W).

        Returns:
            float: The measured optical power.
        """
        pass

    @abstractmethod
    def zero(self) -> None:
        """
        Perform a dark (zero) calibration.
        """
        pass

    @abstractmethod
    def set_wavelength(self, wavelength_nm: float) -> None:
        """
        Set the calibration wavelength in nanometers.

        Args:
            wavelength_nm (float): Wavelength in nanometers.
        """
        pass

    @abstractmethod
    def get_wavelength(self) -> float:
        """
        Return the currently set calibration wavelength in nanometers.

        Returns:
            float: The calibration wavelength in nanometers.
        """
        pass

    @abstractmethod
    def set_integration_time(self, time_ms: float) -> None:
        """
        Set the averaging/integration time in milliseconds.

        Args:
            time_ms (float): Integration time in milliseconds.
        """
        pass

    @abstractmethod
    def get_integration_time(self) -> float:
        """
        Return the current integration time in milliseconds.

        Returns:
            float: The integration time in milliseconds.
        """
        pass

    @abstractmethod
    def set_range(self, auto: bool = True, manual_range: Optional[str] = None) -> None:
        """
        Enable auto-ranging or specify a manual gain range.

        Args:
            auto (bool): If True, enable auto-ranging. If False, use manual_range.
            manual_range (Optional[str]): Manual gain range to set, if auto is False.
        """
        pass

    @abstractmethod
    def get_range(self) -> str:
        """
        Return the current gain range setting.

        Returns:
            str: The current gain range.
        """
        pass

    @abstractmethod
    def min_max_on(self) -> None:
        """
        Enable min/max power tracking.
        """
        pass

    @abstractmethod
    def min_max_off(self) -> None:
        """
        Disable min/max power tracking.
        """
        pass

    @abstractmethod
    def get_min_max_power(self) -> tuple[float, float]:
        """
        Return (min_power, max_power) tracked since last reset.

        Returns:
            tuple[float, float]: Minimum and maximum power values.
        """
        pass

    @property
    @abstractmethod
    def integration_time_control_settings(self) -> dict:
        """
        Return integration time control limits: {min, max, resolution, units}.

        Returns:
            dict: Integration time control settings.
        """
        pass

    @property
    @abstractmethod
    def wavelength_control_settings(self) -> dict:
        """
        Return wavelength control limits: {min, max, resolution, units}.

        Returns:
            dict: Wavelength control settings.
        """
        pass

    @property
    @abstractmethod
    def power_units(self) -> str:
        """
        Get or set power display units (e.g., 'dBm', 'W').

        Returns:
            str: Power display units.
        """
        pass