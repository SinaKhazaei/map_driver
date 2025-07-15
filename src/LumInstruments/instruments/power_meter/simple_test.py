from LumInstruments.instruments.power_meter.map_power_meter import MAPPowerMeter


def float_equal(a, b, tolerance=0.1):
    return abs(a - b) <= tolerance


def main():
    ip = "192.168.1.100"  # Replace with actual chassis IP
    slot = 5
    device = 1

    try:
        print("Creating MAPPowerMeter driver...")
        pm = MAPPowerMeter("tcp", f"{ip}:8100", slot=slot, device=device)

        print("Initializing power meter...")
        pm.initialize()

        # --- Integration Time ---
        print("\nTesting set/get_integration_time")
        itime = 50.0
        pm.set_integration_time(itime)
        actual_itime = pm.get_integration_time()
        assert float_equal(itime, actual_itime), f"Integration time mismatch: {itime} vs {actual_itime}"
        print(f"✓ Integration time set to {actual_itime} ms")

        # --- Wavelength ---
        print("\nTesting set/get_wavelength")
        wl = 1450.0
        pm.set_wavelength(wl)
        actual_wl = pm.get_wavelength()
        assert float_equal(wl, actual_wl), f"Wavelength mismatch: {wl} vs {actual_wl}"
        print(f"✓ Wavelength set to {actual_wl} nm")

        # --- Range Control ---
        print("\nTesting auto range on")
        pm.set_range(auto=True)
        range_mode = pm.get_range()
        print(f"✓ Auto range mode: {range_mode}")

        # --- Measurement ---
        print("\nTesting measure_power()")
        pwr = pm.measure_power()
        print(f"✓ Measured power: {pwr:.2f} {pm.power_units}")

        # --- Zeroing (dark calibration) ---
        print("\nTesting zero()")
        pm.zero()
        print("✓ Dark current zeroing completed")

        # --- Min/Max Capture ---
        print("\nTesting min_max_on/reset_min_max/get_min_max_power")
        pm.min_max_on()
        pm.measure_power()  # stimulate
        min_p, max_p = pm.get_min_max_power()
        print(f"✓ Min/Max power: {min_p:.2f} / {max_p:.2f}")
        assert isinstance(min_p, float) and isinstance(max_p, float)

        print("\nTesting reset_min_max")
        pm.reset_min_max()
        print("✓ Min/Max reset confirmed")

        # --- Settings Info ---
        print("\nQuerying instrument control settings")
        print("Wavelength control:", pm.wavelength_control_settings)
        print("Integration control:", pm.integration_time_control_settings)
        print("Power units:", pm.power_units)
        print("Max log points:", pm.maximum_logging_points)

        print("\n✅ All non-logging power meter tests passed.")

    except Exception as e:
        print("\n❌ TEST FAILED:", str(e))


if __name__ == "__main__":
    main()
