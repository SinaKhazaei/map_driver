# src/lum_instruments/instruments/power/base_power_meter.py

from abc import ABC, abstractmethod
from LumInstruments.instruments.power_meter.power_meter_base import PowerMeterBase
from typing import List, Optional


class LoggingPowerMeterBase(PowerMeterBase, ABC):
    """
    Abstract base for power meters that support high-speed logging.

    Subclasses must implement logging configuration, acquisition, and data retrieval methods.
    """

    @property
    @abstractmethod
    def maximum_logging_points(self) -> int:
        """
        Maximum number of power log points allowed by the instrument.

        Returns:
            int: Maximum number of log points.
        """
        pass

    @abstractmethod
    def configure_logging(
        self,
        number_of_points: int,
        interval_ms: float,
        detectors: str = "",
        max_power: float = 20.0,
    ) -> None:
        """
        Configure logging parameters without starting acquisition.

        Args:
            number_of_points (int): Number of points to log.
            interval_ms (float): Sample interval in milliseconds.
            detectors (str): Detector selection string, if applicable.
            max_power (float): Maximum expected power (for scaling, if needed).
        """
        pass

    @abstractmethod
    def start_logging(self, number_of_points: int, interval_ms: float, max_power: float = 20.0) -> None:
        """
        Start logging with given number of points and sample interval.

        Args:
            number_of_points (int): Number of points to log.
            interval_ms (float): Sample interval in milliseconds.
            max_power (float): Maximum expected power (for scaling, if needed).
        """
        pass

    @abstractmethod
    def start_logging_fast(self) -> None:
        """
        Begin logging immediately using previously configured settings.
        """
        pass

    @abstractmethod
    def start_logging_for_duration(self, total_time_ms: float, max_power: float = 20.0) -> None:
        """
        Start logging based on total time instead of points.

        Args:
            total_time_ms (float): Total logging duration in milliseconds.
            max_power (float): Maximum expected power (for scaling, if needed).
        """
        pass

    @abstractmethod
    def get_logging_data(self, number_of_points: Optional[int] = None, interval_ms: float = 1.0) -> List[float]:
        """
        Waits for logging completion and retrieves data.
        If number_of_points is None, fetches the latest log buffer contents.

        Args:
            number_of_points (Optional[int]): Number of points to retrieve. If None, fetches all available.
            interval_ms (float): Sample interval in milliseconds.

        Returns:
            List[float]: List of logged power values.
        """
        pass

    @abstractmethod
    def get_logging_data_for_duration(self, total_time_ms: float) -> List[float]:
        """
        Convenience wrapper: waits and retrieves logged data based on total time.

        Args:
            total_time_ms (float): Total logging duration in milliseconds.

        Returns:
            List[float]: List of logged power values.
        """
        pass