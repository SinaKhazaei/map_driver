from LumInstruments.instruments.switch.map_switch import MAPSwitch


def int_equal(a, b):
    return int(a) == int(b)


def main():
    ip = "192.168.1.100"  # Replace with your chassis IP
    slot = 3
    device = 1

    try:
        print("Creating MAPSwitch driver...")
        switch = MAPSwitch("tcp", f"{ip}:8100", slot=slot, device=device)

        print("Initializing switch...")
        switch.initialize()

        # --- Basic 1xN test ---
        print("\nTesting set_port/get_port (1xN mode)")
        test_input_port = 2
        switch.set_port(test_input_port)
        actual_input = switch.get_port()
        assert int_equal(test_input_port, actual_input), f"set_port({test_input_port}) failed, got {actual_input}"
        print(f"✓ Port {test_input_port} successfully connected to output 1")

        # --- MxN test (crosspoint) ---
        print("\nTesting set_crosspoint/get_input_for_output (MxN mode)")
        input_port = 3
        output_port = 1
        switch.set_crosspoint(input_port, output_port)
        actual_input = switch.get_input_for_output(output_port)
        assert int_equal(input_port, actual_input), f"set_crosspoint({input_port}, {output_port}) failed, got {actual_input}"
        print(f"✓ Input {input_port} successfully connected to output {output_port}")

        # --- Confirm no-op on repeat ---
        print("\nRe-applying same crosspoint to confirm no-op path")
        switch.set_crosspoint(input_port, output_port)
        print("✓ No error on repeat set_crosspoint call")

        # --- Metadata check ---
        print("\nTesting instrument metadata")
        metadata = switch.populate_instrument_data()
        print("✓ Instrument ID:", metadata.get("IDN", "Unknown"))

        print("\n✅ All MAPSwitch tests passed.")

    except Exception as e:
        print("\n❌ TEST FAILED:", str(e))


if __name__ == "__main__":
    main()
