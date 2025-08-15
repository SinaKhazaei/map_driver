# src/lum_instruments/instruments/powerbar/powerbar_base.py

from abc import ABC, abstractmethod
from typing import Optional
from LumInstruments.core.instrument_base import InstrumentBase


class PowerBarBase(InstrumentBase, ABC):
    """
    Abstract base class for SNMP-controllable power bars (PDUs).

    Subclasses must implement per-outlet control using methods like
    outlet_on(), outlet_off(), is_outlet_on(), and outlet_power_cycle().
    """

    def __init__(
        self,
        interface_or_comm: str,
        address: Optional[str] = None,
        auto_open: bool = True,
        **kwargs
    ) -> None:
        """
        Initialize the power bar base class.

        Args:
            interface_or_comm (str): Interface type or CommInterface instance.
            address (Optional[str]): Instrument address (e.g., "192.168.1.100").
            auto_open (bool): Whether to open the connection on init. Defaults to True.
            **kwargs: Extra parameters forwarded to InstrumentBase.
        """
        super().__init__(interface_or_comm, address, auto_open, **kwargs)

    @property
    @abstractmethod
    def number_of_outlets(self) -> int:
        """
        Return the number of controllable outlets on the power bar.

        Returns:
            int: Number of outlets (e.g., 8).
        """
        pass

    @abstractmethod
    def is_outlet_on(self, outlet: int) -> bool:
        """
        Check if the specified outlet is currently on.

        Args:
            outlet (int): Outlet index (1-based).

        Returns:
            bool: True if the outlet is on, False if off.
        """
        pass

    @abstractmethod
    def outlet_on(self, outlet: int) -> None:
        """
        Turn on the specified outlet.

        Args:
            outlet (int): Outlet index (1-based).
        """
        pass

    @abstractmethod
    def outlet_off(self, outlet: int) -> None:
        """
        Turn off the specified outlet.

        Args:
            outlet (int): Outlet index (1-based).
        """
        pass

    @abstractmethod
    def outlet_power_cycle(self, outlet: int) -> None:
        """
        Power cycle the specified outlet (off → delay → on).

        Args:
            outlet (int): Outlet index (1-based).
        """
        pass

    def validate_outlet(self, outlet: int) -> None:
        """
        Validate the outlet index is within bounds.

        Args:
            outlet (int): Outlet index to validate.

        Raises:
            ValueError: If the outlet is not within [1, number_of_outlets].
        """
        if outlet < 1 or outlet > self.number_of_outlets:
            raise ValueError(f"Invalid outlet index: {outlet}. Must be between 1 and {self.number_of_outlets}.")
