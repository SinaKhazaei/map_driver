# src/LumInstruments/comms/simulated_adapter.py

from __future__ import annotations

import threading
from typing import Callable, Dict, Mapping, Optional, Tuple, Union

from LumInstruments.comms.comm_interface import CommInterface


# -- Public type aliases -------------------------------------------------------

KeyValueWrite = Tuple[str, int]
"""Tuple form used for simple key/value writes (e.g., identifier + int value)."""

Command = Union[str, KeyValueWrite]
"""A command is either a plain string or a (key, value) tuple."""


class SimulatedAdapter(CommInterface):
    """
    Thread-safe simulated communication adapter for offline testing and CI.

    This adapter emulates an instrument connection without real hardware. It is
    intentionally transport‑agnostic and scriptable so a wide range of devices
    can be mocked consistently during development and automated tests.

    Core capabilities:
      - Plain string commands:
          Use `responses` (static map) and/or `response_func` (dynamic handler)
          to define replies for string-based protocols.
      - Tuple key/value writes:
          Accepts `(identifier, int)` to emulate simple register/SNMP-like flows.
          The default behavior implements a generic three-step pattern:
              1) "choose"   — stage a selection mask
              2) "apply"    — apply an action value to the staged selection
              3) "confirm"  — optional finalization step (no-op by default)
      - Binary status query:
          A string query matching `oids["status"]` returns the current status
          register as a zero‑padded binary string (width = `mask_width`).

    Defaults:
      The default identifiers and action values mirror a common bitmask control
      device (ON=4, OFF=3, 8-bit mask) and are compatible with a variety of
      power/control drivers. Override via the constructor as needed.

    Notes:
      - The adapter focuses on deterministic behavior and thread safety.
      - Unknown tuple keys are ignored by default; you can subclass and override
        `_handle_kv_write()` to model device-specific behaviors.
    """

    __slots__ = (
        "_responses",
        "_response_func",
        "_connected",
        "_last_command",
        "_lock",
        "_selected_mask",
        "_status_mask",
        "_oids",
        "_on_value",
        "_off_value",
        "_mask_width",
    )

    # Backing fields (annotated for clarity; slots enforce layout at runtime)
    _responses: Dict[str, str]
    _response_func: Optional[Callable[[str], str]]
    _connected: bool
    _last_command: str
    _lock: threading.Lock
    _selected_mask: int
    _status_mask: int
    _oids: Dict[str, str]
    _on_value: int
    _off_value: int
    _mask_width: int

    def __init__(
        self,
        responses: Optional[Mapping[str, str]] = None,
        response_func: Optional[Callable[[str], str]] = None,
        *,
        # Simple bitmask model configuration
        initial_status_mask: int = 0xFF,
        mask_width: int = 8,
        # Identifiers for the three-step pattern + status query
        oids: Optional[Mapping[str, str]] = None,
        # Action values used by "apply" (defaults are ON=4, OFF=3)
        on_value: int = 4,
        off_value: int = 3,
    ) -> None:
        """
        Initialize the simulated adapter.

        Args:
            responses:
                Optional static map for string-command → response. Useful for
                scripting string protocols without code.
            response_func:
                Optional dynamic handler for string commands. If provided, this
                takes precedence over `responses`.
            initial_status_mask:
                Initial value for the status register (clamped to mask width).
            mask_width:
                Bit width of the status/selection masks (e.g., 8 for 8 outlets).
            oids:
                Optional mapping of string identifiers used by the default
                three-step control pattern and status query. The following keys
                are recognized:
                    - "choose"   : stage a selection bitmask
                    - "apply"    : apply action to the current selection
                    - "confirm"  : optional confirmation step (no-op by default)
                    - "status"   : query identifier returning binary status
                If omitted, sensible defaults are used (compatible with many
                bitmask-controlled devices).
            on_value:
                Integer treated as "turn selected bits ON" when passed to "apply".
            off_value:
                Integer treated as "turn selected bits OFF" when passed to "apply".
        """
        self._responses = dict(responses) if responses else {}
        self._response_func = response_func
        self._connected = False
        self._last_command = ""
        self._lock = threading.Lock()

        # Default identifiers — can be overridden for other devices.
        # These defaults match a common three-step bitmask control layout, and
        # are immediately usable for simulations that expose a status register.
        default_oids: Dict[str, str] = {
            "choose":  ".1.3.6.1.4.1.3808.1.1.2.2.3.1.2",
            "apply":   ".1.3.6.1.4.1.3808.1.1.2.2.3.1.3",
            "confirm": ".1.3.6.1.4.1.3808.1.1.2.2.3.1.1",
            "status":  ".1.3.6.1.4.1.3808.1.1.2.2.2.1.3",
        }
        self._oids = {**default_oids, **(dict(oids) if oids else {})}

        self._mask_width = max(1, int(mask_width))
        mask_all = (1 << self._mask_width) - 1

        self._selected_mask = 0
        self._status_mask = int(initial_status_mask) & mask_all
        self._on_value = int(on_value)
        self._off_value = int(off_value)

    # -------------------------------------------------------------------------
    # CommInterface implementation
    # -------------------------------------------------------------------------

    def open(self) -> None:
        """Mark the simulated connection as open."""
        self._connected = True

    def close(self) -> None:
        """Mark the simulated connection as closed."""
        self._connected = False

    def is_connected(self) -> bool:
        """Return True if the simulated connection is open."""
        return self._connected

    def flush(self) -> None:  # type: ignore[override]
        """
        No-op flush for API parity with typical I/O layers.

        Exposed to avoid conditional logic in drivers that expect a flush method.
        """
        return

    def write(self, cmd: Command) -> None:  # type: ignore[override]
        """
        Send a command to the simulated device.

        - If `cmd` is a tuple (key, value), the internal key/value handler is
          invoked to update simulated state.
        - If `cmd` is a string, it is recorded as the last command; responses
          are provided by the string response machinery.
        """
        with self._lock:
            if isinstance(cmd, tuple):
                key, value = cmd
                self._handle_kv_write(str(key).strip(), int(value))
                self._last_command = f"KV:{key}={value}"
            else:
                self._last_command = str(cmd).strip()

    def read(self) -> str:  # type: ignore[override]
        """
        Read a response for the most recent string command.

        Tuple key/value writes do not produce a read response. For those flows,
        issue a follow-on string query (e.g., a status read) via `query()`.
        """
        return self._dispatch_string_response(self._last_command)

    def query(self, cmd: str) -> str:  # type: ignore[override]
        """
        Send a string command and return a response.

        If `cmd` equals the configured `status` identifier, the current status
        register is returned as a zero‑padded binary string whose width equals
        `mask_width`. Otherwise, falls back to the string response machinery.
        """
        s = cmd.strip()
        if s == self._oids["status"]:
            with self._lock:
                mask_all = (1 << self._mask_width) - 1
                return format(self._status_mask & mask_all, f"0{self._mask_width}b")
        # Fallback: treat as regular string command
        self.write(s)
        return self.read()

    # -------------------------------------------------------------------------
    # Internal helpers
    # -------------------------------------------------------------------------

    def _handle_kv_write(self, key: str, value: int) -> None:
        """
        Update internal state for a tuple key/value write.

        Default behavior implements a generic three-step pattern:
          1) "choose"   — stage a selection bitmask
          2) "apply"    — apply an action to the staged selection
                          (action equality checked against `on_value`/`off_value`)
          3) "confirm"  — placeholder; no state change by default

        Unknown keys are ignored to keep the default behavior minimal. Override
        in a subclass to implement device-specific semantics.
        """
        mask_all = (1 << self._mask_width) - 1

        if key == self._oids["choose"]:
            self._selected_mask = value & mask_all
            return

        if key == self._oids["apply"]:
            selection = self._selected_mask & mask_all
            if value == self._on_value:
                self._status_mask = (self._status_mask | selection) & mask_all
            elif value == self._off_value:
                self._status_mask = (self._status_mask & (~selection)) & mask_all
            return

        if key == self._oids["confirm"]:
            # Provided for symmetry with three-step control flows.
            return

        # Unknown keys: no-op by default.

    def _dispatch_string_response(self, last_cmd: str) -> str:
        """
        Resolve a response for a string command using the dynamic handler first,
        then the static map, and finally a default fallback.
        """
        if self._response_func is not None:
            return self._response_func(last_cmd)
        return self._responses.get(last_cmd.strip(), "SIMULATED_RESPONSE")

    # -------------------------------------------------------------------------
    # Context manager & representation
    # -------------------------------------------------------------------------

    def __enter__(self) -> SimulatedAdapter:
        """Open the connection and return `self` for context manager usage."""
        self.open()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Close the connection when exiting a context manager block."""
        self.close()

    def __str__(self) -> str:
        """Return a concise description of the adapter state."""
        return f"SimulatedAdapter(connected={self._connected})"

    def __del__(self) -> None:
        """Best-effort close during finalization (exceptions suppressed)."""
        try:
            self.close()
        except Exception:
            pass
