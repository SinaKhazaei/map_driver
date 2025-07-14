from LumInstruments.instruments.laser.map_tunable_laser import MAPTunableLaser


def float_equal(a, b, tolerance=0.1):
    return abs(a - b) <= tolerance


def main():
    ip = "192.168.1.100"  # Replace with actual chassis IP
    slot = 4
    device = 1

    try:
        print("Creating laser driver...")
        laser = MAPTunableLaser("tcp", f"{ip}:8100", slot=slot, device=device)

        # --- Limits ---
        wl_limits = laser.wavelength_control_settings
        freq_limits = laser.frequency_control_settings
        pwr_limits = laser.power_control_settings

        print("Wavelength limits:", wl_limits)
        print("Frequency limits:", freq_limits)
        print("Power limits:", pwr_limits)

        # --- Wavelength ---
        print("\nTesting set/get_wavelength")
        test_wl = round((wl_limits["min"] + wl_limits["max"]) / 2, 3)
        laser.set_wavelength(test_wl)
        actual_wl = laser.get_wavelength()
        assert float_equal(test_wl, actual_wl), f"Wavelength mismatch: set {test_wl}, got {actual_wl}"
        print(f"✓ Wavelength set to {actual_wl} nm")

        # --- Frequency ---
        print("\nTesting set/get_frequency")
        test_freq = round((freq_limits["min"] + freq_limits["max"]) / 2, 3)
        laser.set_frequency(test_freq)
        actual_freq = laser.get_frequency()
        assert float_equal(test_freq, actual_freq), f"Frequency mismatch: set {test_freq}, got {actual_freq}"
        print(f"✓ Frequency set to {actual_freq} THz")

        # --- Power ---
        print("\nTesting set/get_power")
        test_pwr = round((pwr_limits["min"] + pwr_limits["max"]) / 2, 2)
        laser.set_power(test_pwr)
        actual_pwr = laser.get_power()
        assert float_equal(test_pwr, actual_pwr), f"Power mismatch: set {test_pwr}, got {actual_pwr}"
        print(f"✓ Power set to {actual_pwr} dBm")

        # --- Output ON/OFF ---
        print("\nTesting output_on")
        laser.output_on()
        assert laser.is_output_on(), "Laser failed to turn ON"
        print("✓ Output ON confirmed")

        print("\nTesting output_off")
        laser.output_off()
        assert not laser.is_output_on(), "Laser failed to turn OFF"
        print("✓ Output OFF confirmed")

        print("\n✅ All tests passed.")

    except Exception as e:
        print("\n❌ TEST FAILED:", str(e))


if __name__ == "__main__":
    main()
