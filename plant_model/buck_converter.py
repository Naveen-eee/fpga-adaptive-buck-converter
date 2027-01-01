"""Averaged CCM buck-converter plant with capacitor ESR."""

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class BuckParameters:
    """Physical parameters for the averaged plant, in SI units."""

    vin: float
    inductance: float
    capacitance: float
    load_resistance: float
    capacitor_esr: float

    def __post_init__(self) -> None:
        for name, value in (
            ("vin", self.vin),
            ("inductance", self.inductance),
            ("capacitance", self.capacitance),
            ("load_resistance", self.load_resistance),
            ("capacitor_esr", self.capacitor_esr),
        ):
            if not math.isfinite(value):
                raise ValueError(f"{name} must be finite")
        if self.vin < 0:
            raise ValueError("vin must be non-negative")
        if self.inductance <= 0:
            raise ValueError("inductance must be positive")
        if self.capacitance <= 0:
            raise ValueError("capacitance must be positive")
        if self.load_resistance <= 0:
            raise ValueError("load_resistance must be positive")
        if self.capacitor_esr < 0:
            raise ValueError("capacitor_esr must be non-negative")


class BuckConverter:
    """Forward-Euler averaged buck model; states are iL and ideal vC."""

    def __init__(self, parameters: BuckParameters) -> None:
        self.parameters = parameters

    def output_voltage(self, inductor_current: float, capacitor_voltage: float) -> float:
        """Return terminal voltage using the algebraic ESR relation."""
        self._validate_state(inductor_current, capacitor_voltage)
        p = self.parameters
        return (capacitor_voltage + p.capacitor_esr * inductor_current) / (
            1.0 + p.capacitor_esr / p.load_resistance
        )

    def derivatives(
        self, inductor_current: float, capacitor_voltage: float, duty: float
    ) -> tuple[float, float, float]:
        """Return diL/dt, dvC/dt, and vout for the current state."""
        self._validate_state(inductor_current, capacitor_voltage)
        self._validate_duty(duty)
        p = self.parameters
        vout = self.output_voltage(inductor_current, capacitor_voltage)
        capacitor_current = inductor_current - vout / p.load_resistance
        di_dt = (duty * p.vin - vout) / p.inductance
        dv_dt = capacitor_current / p.capacitance
        return di_dt, dv_dt, vout

    def step(
        self,
        inductor_current: float,
        capacitor_voltage: float,
        duty: float,
        time_step: float,
    ) -> tuple[float, float, float]:
        """Advance one explicit forward-Euler step and return (iL, vC, vout)."""
        if not math.isfinite(time_step) or time_step <= 0:
            raise ValueError("time_step must be finite and positive")
        di_dt, dv_dt, _ = self.derivatives(inductor_current, capacitor_voltage, duty)
        next_i = inductor_current + time_step * di_dt
        next_vc = capacitor_voltage + time_step * dv_dt
        if not math.isfinite(next_i) or not math.isfinite(next_vc):
            raise FloatingPointError("plant state became non-finite")
        next_vout = self.output_voltage(next_i, next_vc)
        return next_i, next_vc, next_vout

    @staticmethod
    def _validate_state(inductor_current: float, capacitor_voltage: float) -> None:
        if not math.isfinite(inductor_current) or not math.isfinite(capacitor_voltage):
            raise ValueError("plant state values must be finite")

    @staticmethod
    def _validate_duty(duty: float) -> None:
        if not math.isfinite(duty) or not 0.0 <= duty <= 1.0:
            raise ValueError("duty must be finite and between 0 and 1")
