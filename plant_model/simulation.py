"""Run and plot the nominal 50 ms averaged buck-plant simulation."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

try:  # Support both direct execution and package-style imports.
    from .buck_converter import BuckConverter, BuckParameters
    from .parameters import (
        CAPACITANCE,
        CAPACITOR_ESR,
        INITIAL_DUTY,
        INDUCTANCE,
        LOAD_RESISTANCE,
        PLANT_TIME_STEP,
        VIN,
        VREF,
    )
except ImportError:  # pragma: no cover - used by `python plant_model/simulation.py`
    from buck_converter import BuckConverter, BuckParameters
    from parameters import (
        CAPACITANCE,
        CAPACITOR_ESR,
        INITIAL_DUTY,
        INDUCTANCE,
        LOAD_RESISTANCE,
        PLANT_TIME_STEP,
        VIN,
        VREF,
    )


def main() -> None:
    duration = 50e-3
    number_of_steps = int(round(duration / PLANT_TIME_STEP))
    if not np.isclose(number_of_steps * PLANT_TIME_STEP, duration):
        raise ValueError("duration must be an integer multiple of plant time step")

    plant = BuckConverter(
        BuckParameters(
            vin=VIN,
            inductance=INDUCTANCE,
            capacitance=CAPACITANCE,
            load_resistance=LOAD_RESISTANCE,
            capacitor_esr=CAPACITOR_ESR,
        )
    )

    time = np.arange(number_of_steps + 1, dtype=float) * PLANT_TIME_STEP
    inductor_current = np.zeros(number_of_steps + 1, dtype=float)
    capacitor_voltage = np.zeros(number_of_steps + 1, dtype=float)
    output_voltage = np.zeros(number_of_steps + 1, dtype=float)

    output_voltage[0] = plant.output_voltage(0.0, 0.0)
    for index in range(number_of_steps):
        (
            inductor_current[index + 1],
            capacitor_voltage[index + 1],
            output_voltage[index + 1],
        ) = plant.step(
            inductor_current[index],
            capacitor_voltage[index],
            INITIAL_DUTY,
            PLANT_TIME_STEP,
        )

    print(f"Simulation duration: {duration * 1e3:.1f} ms")
    print(f"Plant integration step: {PLANT_TIME_STEP * 1e6:.1f} us")
    print(f"Duty ratio: {INITIAL_DUTY:.6f}")
    print(f"Final inductor current: {inductor_current[-1]:.6f} A")
    print(f"Final capacitor voltage: {capacitor_voltage[-1]:.6f} V")
    print(f"Final output voltage: {output_voltage[-1]:.6f} V (reference {VREF:.3f} V)")

    figure, axes = plt.subplots(3, 1, figsize=(9, 8), sharex=True, constrained_layout=True)
    axes[0].plot(time * 1e3, inductor_current, color="tab:blue")
    axes[0].set_ylabel("Inductor current (A)")
    axes[1].plot(time * 1e3, capacitor_voltage, color="tab:orange")
    axes[1].set_ylabel("Capacitor voltage (V)")
    axes[2].plot(time * 1e3, output_voltage, color="tab:green", label="Output voltage")
    axes[2].axhline(VREF, color="black", linestyle="--", linewidth=1, label="5 V reference")
    axes[2].set_ylabel("Output voltage (V)")
    axes[2].set_xlabel("Time (ms)")
    axes[2].legend(loc="best")
    for axis in axes:
        axis.grid(True, alpha=0.3)
    figure.suptitle("Averaged buck converter startup (fixed nominal duty)")

    plot_path = Path(__file__).resolve().parents[1] / "simulation_results" / "nominal_50ms.png"
    plot_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(plot_path, dpi=150)
    print(f"Plot saved to: {plot_path}")
    plt.show()


if __name__ == "__main__":
    main()
