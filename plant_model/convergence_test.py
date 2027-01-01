"""Compare forward-Euler convergence for the nominal 50 ms startup."""

from pathlib import Path

import numpy as np

try:  # Support direct execution and package-style imports.
    from .buck_converter import BuckConverter, BuckParameters
    from .parameters import (
        CAPACITANCE,
        CAPACITOR_ESR,
        INITIAL_DUTY,
        INDUCTANCE,
        LOAD_RESISTANCE,
        VIN,
        VREF,
    )
except ImportError:  # pragma: no cover - used by direct script execution
    from buck_converter import BuckConverter, BuckParameters
    from parameters import (
        CAPACITANCE,
        CAPACITOR_ESR,
        INITIAL_DUTY,
        INDUCTANCE,
        LOAD_RESISTANCE,
        VIN,
        VREF,
    )


DURATION = 50e-3
TIME_STEPS = (10e-6, 5e-6, 2.5e-6, 1e-6)
SETTLING_BAND_FRACTION = 0.02


def make_plant() -> BuckConverter:
    """Create a fresh plant with the project's nominal parameters."""
    return BuckConverter(
        BuckParameters(
            vin=VIN,
            inductance=INDUCTANCE,
            capacitance=CAPACITANCE,
            load_resistance=LOAD_RESISTANCE,
            capacitor_esr=CAPACITOR_ESR,
        )
    )


def simulate(time_step: float) -> dict[str, np.ndarray | float]:
    """Run a zero-state startup with the same fixed nominal duty ratio."""
    number_of_steps = int(round(DURATION / time_step))
    if not np.isclose(number_of_steps * time_step, DURATION):
        raise ValueError("duration must be an integer multiple of time_step")

    plant = make_plant()
    time = np.arange(number_of_steps + 1, dtype=float) * time_step
    current = np.zeros(number_of_steps + 1, dtype=float)
    capacitor_voltage = np.zeros(number_of_steps + 1, dtype=float)
    output_voltage = np.zeros(number_of_steps + 1, dtype=float)
    output_voltage[0] = plant.output_voltage(0.0, 0.0)

    for index in range(number_of_steps):
        current[index + 1], capacitor_voltage[index + 1], output_voltage[index + 1] = (
            plant.step(current[index], capacitor_voltage[index], INITIAL_DUTY, time_step)
        )

    lower = VREF * (1.0 - SETTLING_BAND_FRACTION)
    upper = VREF * (1.0 + SETTLING_BAND_FRACTION)
    outside = np.flatnonzero((output_voltage < lower) | (output_voltage > upper))
    # Settling time is the first sample after the final excursion outside the
    # inclusive band, so the waveform must remain in-band through 50 ms.
    settling_time = (
        float("nan")
        if outside.size and outside[-1] == time.size - 1
        else float(time[outside[-1] + 1]) if outside.size
        else 0.0
    )

    return {
        "time": time,
        "current": current,
        "capacitor_voltage": capacitor_voltage,
        "output_voltage": output_voltage,
        "final_current": float(current[-1]),
        "final_capacitor_voltage": float(capacitor_voltage[-1]),
        "final_output_voltage": float(output_voltage[-1]),
        "peak_output_voltage": float(np.max(output_voltage)),
        "peak_current": float(np.max(current)),
        "minimum_current": float(np.min(current)),
        "settling_time": settling_time,
    }


METRICS = (
    ("final_current", "Final iL (A)"),
    ("final_capacitor_voltage", "Final vC (V)"),
    ("final_output_voltage", "Final vout (V)"),
    ("peak_output_voltage", "Peak vout (V)"),
    ("peak_current", "Peak iL (A)"),
    ("minimum_current", "Minimum iL (A)"),
    ("settling_time", "Settling time (ms)"),
)


def print_comparison(results: dict[float, dict[str, np.ndarray | float]]) -> None:
    """Print metrics and signed coarse-versus-fine percentage differences."""
    print(f"Settling band: {VREF * (1 - SETTLING_BAND_FRACTION):.3f} to "
          f"{VREF * (1 + SETTLING_BAND_FRACTION):.3f} V (inclusive 2% band around {VREF:.1f} V)")
    headers = ["dt (us)"] + [label for _, label in METRICS]
    print(" | ".join(f"{header:>19}" for header in headers))
    print("-+-".join("-" * 19 for _ in headers))
    for step in TIME_STEPS:
        result = results[step]
        values = [step * 1e6]
        for key, _ in METRICS:
            value = float(result[key])
            values.append(value * 1e3 if key == "settling_time" else value)
        print(" | ".join(f"{value:19.6f}" for value in values))

    print("\nSuccessive-step signed differences (coarser - finer) / |finer| * 100:")
    diff_headers = ["step pair"] + [label for _, label in METRICS]
    print(" | ".join(f"{header:>19}" for header in diff_headers))
    print("-+-".join("-" * 19 for _ in diff_headers))
    for coarse, fine in zip(TIME_STEPS[:-1], TIME_STEPS[1:]):
        cells = [f"{coarse * 1e6:g} -> {fine * 1e6:g} us"]
        for key, _ in METRICS:
            coarse_value = float(results[coarse][key])
            fine_value = float(results[fine][key])
            if not np.isfinite(coarse_value) or not np.isfinite(fine_value) or fine_value == 0:
                cells.append("n/a")
            else:
                difference = (coarse_value - fine_value) / abs(fine_value) * 100.0
                cells.append(f"{difference:.6f}%")
        print(" | ".join(f"{cell:>19}" for cell in cells))


def create_plots(results: dict[float, dict[str, np.ndarray | float]]) -> Path | None:
    """Plot all four time steps; return None with a clear warning if unavailable."""
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("WARNING: matplotlib is not installed; comparison plot was not generated.")
        return None

    figure, axes = plt.subplots(3, 1, figsize=(10, 9), sharex=True, constrained_layout=True)
    for step, result in results.items():
        time_ms = np.asarray(result["time"]) * 1e3
        label = f"{step * 1e6:g} us"
        axes[0].plot(time_ms, result["current"], label=label)
        axes[1].plot(time_ms, result["capacitor_voltage"], label=label)
        axes[2].plot(time_ms, result["output_voltage"], label=label)

    axes[0].set_ylabel("Inductor current (A)")
    axes[0].axhline(0.0, color="black", linestyle=":", linewidth=1)
    axes[1].set_ylabel("Capacitor voltage (V)")
    axes[2].set_ylabel("Output voltage (V)")
    axes[2].set_xlabel("Time (ms)")
    axes[2].axhspan(
        VREF * (1 - SETTLING_BAND_FRACTION),
        VREF * (1 + SETTLING_BAND_FRACTION),
        color="gray",
        alpha=0.15,
        label="2% settling band",
    )
    axes[2].axhline(VREF, color="black", linestyle="--", linewidth=1, label="5 V reference")
    for axis in axes:
        axis.grid(True, alpha=0.3)
        axis.legend(loc="best")
    figure.suptitle("Synchronous buck startup: Euler time-step convergence")

    plot_path = Path(__file__).resolve().parents[1] / "simulation_results" / "convergence_comparison.png"
    plot_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(plot_path, dpi=150)
    plt.show()
    return plot_path


def verify_reverse_current_permitted() -> None:
    """Check that the plant accepts and preserves a negative-current state."""
    negative_current = -0.1
    next_current, _, _ = make_plant().step(
        negative_current, VREF, INITIAL_DUTY, TIME_STEPS[-1]
    )
    if next_current >= 0:
        raise AssertionError("negative-current state was unexpectedly clamped or crossed zero")
    print(
        "Reverse-current check: permitted (accepted iL=-0.100000 A; "
        f"one step produced iL={next_current:.6f} A, with no zero-current clamp)."
    )


def main() -> None:
    results = {time_step: simulate(time_step) for time_step in TIME_STEPS}
    print_comparison(results)
    verify_reverse_current_permitted()
    plot_path = create_plots(results)
    if plot_path is not None:
        print(f"Comparison plot saved to: {plot_path}")


if __name__ == "__main__":
    main()
