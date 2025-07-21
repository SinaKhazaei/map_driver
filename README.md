
# Lumentum Instruments Python Drivers

## Notes and Acknowledgments

This project provides a unified Python interface for controlling Lumentum laboratory instruments, including lasers, power meters, switches, and more.

### Contributors
- Mohamed Amine Bessrour

## Installation Guide


### Requirements

- **Minimum Python version:** 3.11

### Dependencies

- **Required:**
  - `comms_library` (installed automatically from GitHub)

- **Development (optional):**
  - `pytest` (testing)
  - `black` (code formatting)
  - `flake8` (linting)
  - `mypy` (type checking)
  - `isort` (import sorting)
  - `pre-commit` (git hooks)

All dependencies are managed via `pyproject.toml` and installed automatically when you run the setup steps below.

### 1. Clone the Repository
```sh
git clone https://github.com/lite-dv/lumentum_instruments.git
cd lumentum_instruments
```

### 2. Set Up a Virtual Environment (Recommended)
You can use the provided setup script (works on both Windows and Linux):
```sh
python scripts/setup.py
```
This will create a `.venv` folder and install all dependencies in editable mode, including development tools.

Alternatively, you can set up manually:
#### On Windows
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -e .[dev]
```
#### On Linux/macOS
```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
```

## How to Use the Drivers

Drivers are organized under `src/LumInstruments/instruments/` by instrument type:

- `laser/` — Tunable lasers
- `power_meter/` — Power meters
- `switch/` — Optical switches
- `map/` — MAP chassis and cassettes

Each driver provides a Python class for controlling the instrument. All drivers inherit from a common base and use a flexible communication interface (GPIB, socket, simulation, etc.).

### Example: Using a Tunable Laser Driver

```python
from LumInstruments.instruments.laser.map_tunable_laser import MAPTunableLaser

# Create laser instance
laser = MAPTunableLaser("tcp", "192.168.1.100:8100", slot=4, device=1)

# Set wavelength
laser.set_wavelength(1550.0)
print(f"Wavelength set to: {laser.get_wavelength()} nm")

# Set frequency
laser.set_frequency(193.5)
print(f"Frequency set to: {laser.get_frequency()} THz")

# Set power
laser.set_power(10.0)
print(f"Power set to: {laser.get_power()} dBm")

# Turn output on
laser.output_on()
print("Laser output enabled.")

# Turn output off
laser.output_off()
print("Laser output disabled.")

# Print control settings
print("Wavelength control:", laser.wavelength_control_settings)
print("Frequency control:", laser.frequency_control_settings)
print("Power control:", laser.power_control_settings)
```
### Example: Using a Power Meter Driver

```python
from LumInstruments.instruments.power_meter.map_power_meter import MAPPowerMeter

# Create power meter instance
pm = MAPPowerMeter("tcp", "192.168.1.100:8100", slot=5, device=1)

# Set integration time
pm.set_integration_time(50.0)
print(f"Integration time set to: {pm.get_integration_time()} ms")

# Set wavelength
pm.set_wavelength(1450.0)
print(f"Wavelength set to: {pm.get_wavelength()} nm")

# Set auto range
pm.set_range(auto=True)
print(f"Range mode: {pm.get_range()}")

# Measure power
power = pm.measure_power()
print(f"Measured power: {power:.2f} {pm.power_units}")

# Zero (dark calibration)
pm.zero()
print("Dark current zeroing completed.")

# Min/Max capture
pm.min_max_on()
pm.measure_power()  # stimulate
min_p, max_p = pm.get_min_max_power()
print(f"Min/Max power: {min_p:.2f} / {max_p:.2f}")
pm.reset_min_max()
print("Min/Max reset confirmed.")

# Print control settings
print("Wavelength control:", pm.wavelength_control_settings)
print("Integration control:", pm.integration_time_control_settings)
print("Power units:", pm.power_units)
print("Max log points:", pm.maximum_logging_points)
```
### Example: Using a Switch Driver

```python
from LumInstruments.instruments.switch.map_switch import MAPSwitch

# Create switch instance
switch = MAPSwitch("tcp", "192.168.1.100:8100", slot=3, device=1)

# Set port (1xN mode)
switch.set_port(2)
print(f"Port {switch.get_port()} is connected to output 1.")

# Set crosspoint (MxN mode)
switch.set_crosspoint(3, 1)
print(f"Input {switch.get_input_for_output(1)} is connected to output 1.")

# Get instrument metadata
metadata = switch.populate_instrument_data()
print("Instrument metadata:", metadata)
```
## Directory Structure

- `src/LumInstruments/comms/` — Communication adapters (GPIB, socket, simulation)
- `src/LumInstruments/core/` — Instrument base classes and exceptions
- `src/LumInstruments/instruments/` — Instrument drivers by type
- `tests/` — Unit tests
- `docs/` — Documentation

## License

Proprietary - Internal Use Only
