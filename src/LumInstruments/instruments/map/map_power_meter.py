class MapPowerMeter:
    """
    Driver for Viavi MAP Series Optical Power Meters (MAP-200/300).
    
    Provides high-level control of a MAP Optical Power Meter module, wrapping around a CassetteCommAdapter or MapChassisInterface for communication.
    """
    def __init__(self, interface_or_comm, address=None, slot=None, device=None, auto_open=True, **kwargs):
        """
        Initialize the MapPowerMeter driver.
        
        :param interface_or_comm: Either a MapChassisInterface (to create a new cassette communication) or an existing CassetteCommAdapter.
        :param address: Chassis address or identifier (if interface_or_comm is a chassis interface).
        :param slot: Slot number in the chassis where the power meter module resides.
        :param device: Device (channel) number on the module.
        :param auto_open: If True, automatically open communication and query control limits.
        :param kwargs: Additional options passed to the comm adapter (if created).
        """
        if interface_or_comm is None:
            raise ValueError("interface_or_comm must be a MapChassisInterface or CassetteCommAdapter instance")
        # Determine type of interface_or_comm and initialize communication
        if interface_or_comm.__class__.__name__ == "CassetteCommAdapter":
            self.comm = interface_or_comm
        else:
            # Create a new CassetteCommAdapter for the given chassis interface and module location
            self.comm = CassetteCommAdapter(interface_or_comm, address, slot, device, **kwargs)
        # Store device number for use in SCPI commands
        if device is not None:
            self._device = device
        elif hasattr(self.comm, "device"):
            self._device = getattr(self.comm, "device")
        else:
            self._device = None
        
        # Initialize control limits placeholders
        self.wavelength_limits = None  # type: tuple[float, float]
        self.integration_time_limits = None  # type: tuple[float, float]
        
        # Open communication and populate limits if requested
        if auto_open:
            if hasattr(self.comm, "open"):
                self.comm.open()
            try:
                self.populate_control_limits()
            except Exception:
                pass
        
        # Logging configuration storage
        self._log_points = None
        self._log_interval = None
        self._log_detectors = ""
        self._log_max_power = None
    
    def get_power(self) -> float:
        """Measure and return the current optical power reading in the configured unit (dBm or W)."""
        cmd = ":FETCh:POWer?"
        if self._device is not None:
            cmd += f" {self._device}"
        # Query instrument for current power reading:contentReference[oaicite:0]{index=0}
        response = self.comm.query(cmd)
        try:
            power = float(response)
        except ValueError:
            raise RuntimeError(f"Unexpected response for power query: {response}")
        return power
    
    def get_min_max_power(self) -> tuple[float, float]:
        """Get the minimum and maximum measured power since the last reset, as a tuple (min_power, max_power)."""
        min_val = float(self.comm.query(":CALCulate:POWer:MINimum?"))
        max_val = float(self.comm.query(":CALCulate:POWer:MAXimum?"))
        return (min_val, max_val)
    
    def reset_min_max(self):
        """Reset the tracked minimum and maximum power readings on the instrument."""
        self.comm.write(":CALCulate:POWer:MINimum:RESet")
        self.comm.write(":CALCulate:POWer:MAXimum:RESet")
    
    def set_wavelength(self, wavelength_nm: float):
        """Set the measurement wavelength calibration for the power meter (in nanometers)."""
        self.comm.write(f":SENS:POWer:WAVelength {wavelength_nm} nm")
    
    def get_wavelength(self) -> float:
        """Query the currently set wavelength (in nanometers)."""
        response = self.comm.query(":SENS:POWer:WAVelength?")
        return float(response)
    
    def set_integration_time(self, time_ms: float):
        """Set the integration (averaging) time for power measurements (in milliseconds)."""
        time_sec = time_ms / 1000.0
        self.comm.write(f":SENS:POWer:ATIMe {time_sec}")
    
    def get_integration_time(self) -> float:
        """Get the current integration (averaging) time setting in milliseconds."""
        response = self.comm.query(":SENS:POWer:ATIMe?")
        time_sec = float(response)
        return time_sec * 1000.0
    
    def set_unit(self, unit: str):
        """Set the measurement unit for power readings ('dBm' or 'W')."""
        unit_str = unit.strip().upper()
        if unit_str not in ("DBM", "W"):
            raise ValueError("Unit must be 'dBm' or 'W'")
        self.comm.write(f":SENS:POWer:UNIT {unit_str}")
    
    def get_unit(self) -> str:
        """Get the currently configured unit for power readings ('dBm' or 'W')."""
        response = self.comm.query(":SENS:POWer:UNIT?")
        return response.strip()
    
    def enable_auto_range(self, flag: bool):
        """Enable or disable auto-ranging. If disabled, the meter stays on the current manual range."""
        state = "ON" if flag else "OFF"
        self.comm.write(f":SENS:POWer:RANGe:AUTO {state}")  # Toggle auto-range:contentReference[oaicite:1]{index=1}
    
    def is_auto_range_enabled(self) -> bool:
        """Return True if auto-ranging is currently enabled, False otherwise."""
        response = self.comm.query(":SENS:POWer:RANGe:AUTO?")
        resp = response.strip().upper()
        return resp in ("1", "ON")
    
    def set_manual_range(self, high: int, low: int):
        """Manually set the allowable range indices for measurements (high and low range indices)."""
        self.comm.write(f":SENS:POWer:RANGe {high},{low}")
    
    def get_manual_range(self) -> tuple[int, int, int]:
        """Get the current manual range setting as (high_index, low_index, active_index)."""
        response = self.comm.query(":SENS:POWer:RANGe?")
        parts = response.strip().split(",")
        if len(parts) >= 3:
            return (int(parts[0]), int(parts[1]), int(parts[2]))
        elif len(parts) == 2:
            return (int(parts[0]), int(parts[1]), int(parts[0]))
        else:
            raise RuntimeError(f"Unexpected response for manual range query: '{response}'")
    
    def zero(self):
        """Perform a zero offset (dark current) calibration for the power meter."""
        self.comm.write(":SENS:POWer:ZERO")
    
    def configure_logging(self, number_of_points: int, interval_ms: float, detectors: str = "", max_power: float = 20.0):
        """
        Configure data logging parameters.
        
        :param number_of_points: Number of data points to log (max 100000).
        :param interval_ms: Interval between samples in milliseconds.
        :param detectors: Optional comma-separated list of detector (device) numbers to log. Default is current device.
        :param max_power: Expected maximum power level in dBm (used to optimize range if needed).
        """
        if number_of_points > self.maximum_logging_points:
            raise ValueError(f"number_of_points exceeds maximum allowed ({self.maximum_logging_points})")
        self._log_points = number_of_points
        self._log_interval = interval_ms
        self._log_detectors = detectors.strip()
        self._log_max_power = max_power
        det_list = []
        if self._log_detectors == "" or self._log_detectors is None:
            det = str(self._device if self._device is not None else 1)
            det_list.append(det)
        else:
            det_list = [d.strip() for d in self._log_detectors.split(",") if d.strip()]
        for det in det_list:
            self.comm.write(f":CONF:DATA:POINts {number_of_points},{det}")
            interval_sec = interval_ms / 1000.0
            self.comm.write(f":CONF:DATA:INTerval {interval_sec},{det}")
            try:
                self.comm.write(f":CONF:DATA:MAXP {max_power},{det}")
            except Exception:
                pass
        return None
    
    def start_logging(self):
        """Start the logging acquisition using the previously configured settings."""
        if self._log_points is None or self._log_interval is None:
            raise RuntimeError("Logging not configured. Call configure_logging first.")
        if self._log_detectors and self._log_detectors.strip() != "":
            det_list = [d.strip() for d in self._log_detectors.split(",") if d.strip()]
        else:
            det_list = [str(self._device if self._device is not None else 1)]
        for det in det_list:
            self.comm.write(f":INIT:DATA {det}")
        # The instrument will start data acquisition. This call does not wait for completion.
    
    def start_logging_fast(self, detectors: str = ""):
        """
        Start data logging at the fastest possible rate with maximum points.
        
        This uses the minimum allowable sampling interval and captures the maximum number of points (100000).
        Optionally, a detectors list can be provided to specify channels (defaults to current device).
        """
        min_interval_ms = 0.0
        if self.integration_time_limits:
            min_interval_ms = self.integration_time_limits[0]
        if not min_interval_ms or min_interval_ms <= 0:
            min_interval_ms = 0.1  # 0.1 ms default if unknown
        self.configure_logging(self.maximum_logging_points, min_interval_ms, detectors, max_power=self._log_max_power or 20.0)
        self.start_logging()
    
    def start_logging_for_duration(self, duration_ms: float, interval_ms: float, detectors: str = "", max_power: float = 20.0):
        """
        Configure and start logging for a specific duration.
        
        Calculates the required number of points from the duration and interval, then configures and starts logging.
        """
        import math
        points = math.ceil(duration_ms / interval_ms)
        if points > self.maximum_logging_points:
            points = self.maximum_logging_points
        self.configure_logging(points, interval_ms, detectors, max_power)
        self.start_logging()
    
    def get_logging_data(self):
        """
        Retrieve the logged data after a logging session completes.
        
        :return: If a single detector was logged, returns a list of float readings. 
                 If multiple detectors were logged, returns a dict {detector_number: [readings]}.
        """
        if self._log_points is None:
            raise RuntimeError("Logging was not configured.")
        if self._log_detectors and self._log_detectors.strip() != "":
            det_list = [d.strip() for d in self._log_detectors.split(",") if d.strip()]
        else:
            det_list = [str(self._device if self._device is not None else 1)]
        if len(det_list) == 1:
            return self._fetch_data_for_detector(det_list[0])
        results = {}
        for det in det_list:
            results[int(det)] = self._fetch_data_for_detector(det)
        return results
    
    def get_logging_data_for_duration(self, duration_ms: float, interval_ms: float, detectors: str = "", max_power: float = 20.0):
        """
        Convenience method to perform logging for a fixed duration and return the data.
        
        This will configure logging for the given duration and interval, start it, wait for completion, and then return the data.
        """
        self.start_logging_for_duration(duration_ms, interval_ms, detectors, max_power)
        import time
        time.sleep(duration_ms / 1000.0 + 0.1)
        return self.get_logging_data()
    
    @property
    def maximum_logging_points(self) -> int:
        """Maximum number of data points the power meter can log in a single session."""
        return 100000
    
    def populate_control_limits(self):
        """
        Query the instrument for control limits (such as wavelength and integration time ranges) and cache them.
        
        Populates `wavelength_limits` (min, max wavelength in nm) and `integration_time_limits` (min, max integration time in ms).
        """
        response = self.comm.query(":CONF?")
        if not response:
            raise RuntimeError("No response to :CONF? query for control limits")
        import re
        nums = re.findall(r"[-+]?\d*\.?\d+(?:[Ee][-+]?\d+)?", response)
        if len(nums) >= 4:
            min_wav = float(nums[0]); max_wav = float(nums[1])
            min_int = float(nums[2]); max_int = float(nums[3])
            if min_int < 1e-3 or max_int <= 10:
                min_int_ms = min_int * 1000.0
                max_int_ms = max_int * 1000.0
            else:
                min_int_ms = min_int
                max_int_ms = max_int
            self.wavelength_limits = (min_wav, max_wav)
            self.integration_time_limits = (min_int_ms, max_int_ms)
        else:
            self.wavelength_limits = None
            self.integration_time_limits = None
    
    def _fetch_data_for_detector(self, det: str):
        """
        Internal helper to fetch logged data for a specific detector (channel).
        
        Returns a list of floats representing the logged power values.
        """
        response = self.comm.query(f":FETCh:DATA? {det}")
        data = []
        if isinstance(response, (bytes, bytearray)):
            resp_bytes = bytes(response)
            if resp_bytes and resp_bytes[0] == ord('#'):
                header_len = int(chr(resp_bytes[1]))
                data_len = int(resp_bytes[2:2+header_len].decode('ascii'))
                data_bytes = resp_bytes[2+header_len:2+header_len+data_len]
                if len(data_bytes) == self._log_points * 8:
                    import struct
                    data = list(struct.unpack(f">{self._log_points}d", data_bytes))
                elif len(data_bytes) == self._log_points * 4:
                    import struct
                    data = list(struct.unpack(f">{self._log_points}f", data_bytes))
                else:
                    try:
                        ascii_text = data_bytes.decode('ascii')
                        data = [float(x) for x in ascii_text.strip().split(",") if x]
                    except Exception:
                        raise RuntimeError("Unable to parse data block from instrument.")
            else:
                try:
                    text = resp_bytes.decode('ascii')
                    data = [float(x) for x in text.strip().split(",") if x]
                except Exception as e:
                    raise RuntimeError(f"Unable to parse instrument data: {e}")
        else:
            text = str(response).strip()
            if text.startswith("#"):
                header_len = int(text[1])
                data_len = int(text[2:2+header_len])
                data_block = text[2+header_len:2+header_len+data_len]
                try:
                    data_bytes = data_block.encode('latin-1')
                    if len(data_bytes) == self._log_points * 8:
                        import struct
                        data = list(struct.unpack(f">{self._log_points}d", data_bytes))
                    elif len(data_bytes) == self._log_points * 4:
                        import struct
                        data = list(struct.unpack(f">{self._log_points}f", data_bytes))
                    else:
                        data = [float(x) for x in data_block.strip().split(",") if x]
                except Exception:
                    data = [float(x) for x in data_block.strip().split(",") if x]
            else:
                if "," in text:
                    data = [float(x) for x in text.split(",") if x]
                elif text == "":
                    data = []
                else:
                    try:
                        val = float(text)
                        data = [val]
                    except:
                        data = []
        return data
