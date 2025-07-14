from typing import Dict
from LumInstruments.instruments.map.chassis_interface import MapChassisInterface
from LumInstruments.instruments.map.cassette_comm import CassetteCommAdapter
from LumInstruments.instruments.switch.switch_base import SwitchBase


class MAPSwitch(SwitchBase):
    """
    Driver for Viavi MAP Cassette Optical Switch (1xN or MxN configuration).
    """

    def __init__(self, interface_or_comm: str, address: str, slot: int, device: int = 1, timeout_sec: int = 5, **kwargs):
        # Step 1: Resolve chassis port
        chassis = MapChassisInterface(interface_or_comm, address, auto_open=True)
        port = chassis.get_cassette_port(slot)
        chassis.dispose()

        # Step 2: Connect to cassette
        ip_only = address.split(":")[0]
        cassette_address = f"{ip_only}:{port}"
        cassette = CassetteCommAdapter(interface_or_comm, cassette_address, slot=slot, device=device, auto_open=True)
        self.cassette = cassette
        self.slot = slot
        self.device = device
        self.timeout = timeout_sec

        self._input_port_setting = 0
        self._output_port_setting = 0

        # Step 3: Initialize base class
        super().__init__(interface_or_comm, cassette_address, auto_open=False, **kwargs)

    def initialize(self) -> None:
        """
        Clear instrument status and reset cached state.
        """
        self.cassette.comm.flush()
        self.clear_cached_state()

        status = int(self.cassette.query_scpi(":TEST?"))
        if status != 0:
            raise RuntimeError(f"MAPSwitch failed self-test with status code: {status}")

    def clear_cached_state(self) -> None:
        """
        Clears cached port connection state.
        """
        self._input_port_setting = 0
        self._output_port_setting = 0

    def set_port(self, port: int) -> None:
        """
        Set a 1xN switch input port connection to fixed output (port 1).
        """
        self.set_crosspoint(port, 1)

    def set_crosspoint(self, input_port: int, output_port: int) -> None:
        """
        Connect specified input port to specified output port.
        """
        if (input_port != self._input_port_setting or output_port != self._output_port_setting):
            self.cassette.send_with_opc(
                f"ROUT:CLOS {self.device},{output_port},{input_port}",
                timeout_sec=self.timeout
            )

            confirmed_input = int(self.cassette.query_scpi_opc(f":ROUT:CLOS? {self.device},{output_port}", True))
            if confirmed_input != input_port:
                raise RuntimeError(
                    f"Switch failed to connect input {input_port} to output {output_port} (confirmed: {confirmed_input})"
                )

            self._input_port_setting = input_port
            self._output_port_setting = output_port

    def get_port(self) -> int:
        """
        Get input port connected to output 1.
        """
        return self.get_input_for_output(1)

    def get_input_for_output(self, output_port: int) -> int:
        """
        Get input port currently connected to the given output port.
        """
        return int(self.cassette.query_scpi(f":ROUT:CLOS? {self.device},{output_port}"))

    def populate_instrument_data(self) -> Dict[str, str]:
        """
        Returns metadata using *IDN? and :INFORMATION? from the cassette.
        """
        return self.cassette.populate_instrument_data()

    def send(self, command: str) -> None:
        self.cassette.send_with_opc(command, timeout_sec=self.timeout)

    def receive(self) -> str:
        return self.cassette.receive()

    def query(self, command: str) -> str:
        return self.cassette.query(command)
