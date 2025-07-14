# src/lum_instruments/instruments/laser/tunable_laser_base.py

from abc import ABC, abstractmethod
from typing import Dict, Optional
from LumInstruments.core.instrument_base import InstrumentBase


class TunableLaserBase(InstrumentBase, ABC):
    """
    Abstract base class for tunable lasers.

    Subclasses must implement power, wavelength, and frequency control as well as output enable/disable.
    Provides property interfaces for describing control setting ranges.
    """

    def __init__(
        self,
        interface_or_comm: str,
        address: Optional[str] = None,
        auto_open: bool = True,
        **kwargs
    ) -> None:
        """
        Initialize the tunable laser base class.

        Args:
            interface_or_comm (str): Interface type or CommInterface instance.
            address (Optional[str]): Instrument address.
            auto_open (bool): Whether to open the connection on init. Defaults to True.
            **kwargs: Extra parameters forwarded to InstrumentBase.
        """
        super().__init__(interface_or_comm, address, auto_open, **kwargs)

    # --- Properties to describe control setting ranges ---

    @property
    @abstractmethod
    def power_control_settings(self) -> Dict[str, float]:
        """
        Return min/max/resolution for power control in dBm.

        Returns:
            Dict[str, float]: Example: {'min': -20.0, 'max': 10.0, 'resolution': 0.01}
        """
        pass

    @property
    @abstractmethod
    def wavelength_control_settings(self) -> Dict[str, float]:
        """
        Return min/max/resolution for wavelength control in nm.

        Returns:
            Dict[str, float]: Example: {'min': 1520.0, 'max': 1570.0, 'resolution': 0.01}
        """
        pass

    @property
    @abstractmethod
    def frequency_control_settings(self) -> Dict[str, float]:
        """
        Return min/max/resolution for frequency control in THz.

        Returns:
            Dict[str, float]: Example: {'min': 191.3, 'max': 197.0, 'resolution': 0.001}
        """
        pass

    # --- Laser state and control methods ---

    @abstractmethod
    def set_power(self, power_dBm: float) -> None:
        """
        Set output power in dBm.

        Args:
            power_dBm (float): Desired output power in dBm.
        """
        pass

    @abstractmethod
    def get_power(self) -> float:
        """
        Get current output power in dBm.

        Returns:
            float: Current output power in dBm.
        """
        pass

    @abstractmethod
    def set_wavelength(self, wavelength_nm: float) -> None:
        """
        Set wavelength in nm.

        Args:
            wavelength_nm (float): Desired wavelength in nanometers.
        """
        pass

    @abstractmethod
    def get_wavelength(self) -> float:
        """
        Get current wavelength in nm.

        Returns:
            float: Current wavelength in nanometers.
        """
        pass

    @abstractmethod
    def set_frequency(self, frequency_THz: float) -> None:
        """
        Set optical frequency in THz.

        Args:
            frequency_THz (float): Desired optical frequency in THz.
        """
        pass

    @abstractmethod
    def get_frequency(self) -> float:
        """
        Get current optical frequency in THz.

        Returns:
            float: Current optical frequency in THz.
        """
        pass

    @abstractmethod
    def output_on(self) -> None:
        """
        Enable laser output.
        """
        pass

    @abstractmethod
    def output_off(self) -> None:
        """
        Disable laser output.
        """
        pass

    @abstractmethod
    def is_output_on(self) -> bool:
        """
        Return True if output is enabled, False otherwise.

        Returns:
            bool: True if output is enabled, False otherwise.
        """
        pass
