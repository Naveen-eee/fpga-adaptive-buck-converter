"""Generate controlled pulse-response datasets for capacitor health cases."""

import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

try:  # Support both direct execution and package-style imports.
    from .buck_converter import BuckConverter, BuckParameters
    from .parameters import (
        INDUCTANCE,
        LOAD_RESISTANCE,
        VIN,
        VREF,
    )
except ImportError:  # pragma: no cover - used by direct script execution
    from buck_converter import BuckConverter, BuckParameters
    from parameters import INDUCTANCE, LOAD_RESISTANCE, VIN, VREF


DUTY_NOMINAL = VREF / VIN
DUTY_PULSE_AMPLITUDE = 0.0025
PLANT_STEP = 1e-6
PULSE_DURATION = 2e-3
POST_PULSE_DURATION = 25e-3
INITIAL_INDUCTOR_CURRENT = VREF / LOAD_RESISTANCE
INITIAL_CAPACITOR_VOLTAGE = VREF

CONDITIONS = (
    {"name": "healthy", "label": "Healthy", "capacitance": 470e-6, "esr": 0.1},
    {"name": "reduced_capacitance", "label": "Reduced capacitance", "capacitance": 376e-6, "esr": 0.1},
    {"name": "increased_esr", "label": "Increased ESR", "capacitance": 470e-6, "esr": 0.2},
    {"name": "combined_degradation", "label": "Combined degradation", "capacitance": 376e-6, "esr": 0.2},
)


def make_plant(capacitance: float, esr: float) -> BuckConverter:
    return BuckConverter(
        BuckParameters(
            vin=VIN,
            inductance=INDUCTANCE,
            capacitance=capacitance,
            load_resistance=LOAD_RESISTANCE,
            capacitor_esr=esr,
        )
    )


def verify_initial_operating_point(plant: BuckConverter, label: str) -> dict[str, float]:
    """Check equilibrium at iL=Vref/R and vC=Vref for this ESR value."""
    vout = plant.output_voltage(INITIAL_INDUCTOR_CURRENT, INITIAL_CAPACITOR_VOLTAGE)
    capacitor_current = INITIAL_INDUCTOR_CURRENT - vout / LOAD_RESISTANCE
    di_dt, dv_dt, _ = plant.derivatives(
        INITIAL_INDUCTOR_CURRENT, INITIAL_CAPACITOR_VOLTAGE, DUTY_NOMINAL
    )
    checks = (vout - VREF, capacitor_current, di_dt, dv_dt)
    if not all(abs(value) < 1e-8 for value in checks):
        raise ValueError(f"{label} initial state is not a steady state: {checks}")
    return {
        "initial_vout": vout,
        "initial_ic": capacitor_current,
        "initial_di_dt": di_dt,
        "initial_dv_dt": dv_dt,
    }


def run_experiment(condition: dict[str, float | str]) -> dict[str, np.ndarray | dict[str, float]]:
    capacitance = float(condition["capacitance"])
    esr = float(condition["esr"])
    label = str(condition["label"])
    plant = make_plant(capacitance, esr)
    initial_check = verify_initial_operating_point(plant, label)

    pulse_steps = int(round(PULSE_DURATION / PLANT_STEP))
    post_steps = int(round(POST_PULSE_DURATION / PLANT_STEP))
    total_steps = pulse_steps + post_steps
    time = np.arange(total_steps + 1, dtype=float) * PLANT_STEP
    duty = np.full(total_steps + 1, DUTY_NOMINAL, dtype=float)
    duty[:pulse_steps] = DUTY_NOMINAL + DUTY_PULSE_AMPLITUDE
    if np.any((duty < 0.0) | (duty > 1.0)):
        raise ValueError("pulse duty must remain between 0 and 1")

    current = np.empty(total_steps + 1, dtype=float)
    capacitor_voltage = np.empty(total_steps + 1, dtype=float)
    output_voltage = np.empty(total_steps + 1, dtype=float)
    capacitor_current = np.empty(total_steps + 1, dtype=float)
    current[0] = INITIAL_INDUCTOR_CURRENT
    capacitor_voltage[0] = INITIAL_CAPACITOR_VOLTAGE
    output_voltage[0] = plant.output_voltage(current[0], capacitor_voltage[0])
    capacitor_current[0] = current[0] - output_voltage[0] / LOAD_RESISTANCE

    for index in range(total_steps):
        current[index + 1], capacitor_voltage[index + 1], output_voltage[index + 1] = (
            plant.step(current[index], capacitor_voltage[index], duty[index], PLANT_STEP)
        )
        capacitor_current[index + 1] = (
            current[index + 1] - output_voltage[index + 1] / LOAD_RESISTANCE
        )

    voltage_deviation = output_voltage - VREF
    current_deviation = current - INITIAL_INDUCTOR_CURRENT
    metrics = {
        "peak_voltage_deviation": float(np.max(np.abs(voltage_deviation))),
        "peak_current_deviation": float(np.max(np.abs(current_deviation))),
        "peak_output_voltage": float(np.max(output_voltage)),
        "minimum_output_voltage": float(np.min(output_voltage)),
        "peak_inductor_current": float(np.max(current)),
        "minimum_inductor_current": float(np.min(current)),
        "peak_esr_voltage_component": float(np.max(np.abs(output_voltage - capacitor_voltage))),
        "final_output_voltage": float(output_voltage[-1]),
        "final_inductor_current": float(current[-1]),
    }
    return {
        "time": time,
        "duty": duty,
        "inductor_current": current,
        "capacitor_voltage": capacitor_voltage,
        "output_voltage": output_voltage,
        "capacitor_current": capacitor_current,
        "initial_check": initial_check,
        "metrics": metrics,
    }


def write_dataset(path: Path, result: dict[str, np.ndarray | dict[str, float]]) -> None:
    columns = (
        "time_s",
        "duty",
        "inductor_current_A",
        "capacitor_voltage_V",
        "output_voltage_V",
        "capacitor_current_A",
    )
    arrays = [
        np.asarray(result["time"]),
        np.asarray(result["duty"]),
        np.asarray(result["inductor_current"]),
        np.asarray(result["capacitor_voltage"]),
        np.asarray(result["output_voltage"]),
        np.asarray(result["capacitor_current"]),
    ]
    with path.open("w", newline="", encoding="utf-8") as dataset:
        writer = csv.writer(dataset)
        writer.writerow(columns)
        writer.writerows(zip(*arrays))


def write_comparison_plot(output_dir: Path, results: dict[str, dict]) -> Path:
    figure, axes = plt.subplots(2, 2, figsize=(12, 8), sharex=True, constrained_layout=True)
    panels = (
        (axes[0, 0], "inductor_current", "Inductor current (A)"),
        (axes[0, 1], "capacitor_voltage", "Ideal capacitor voltage (V)"),
        (axes[1, 0], "output_voltage", "Output voltage (V)"),
        (axes[1, 1], "capacitor_current", "Capacitor branch current (A)"),
    )
    for key, result in results.items():
        condition = next(item for item in CONDITIONS if item["name"] == key)
        time_ms = np.asarray(result["time"]) * 1e3
        for axis, field, ylabel in panels:
            axis.plot(time_ms, result[field], label=str(condition["label"]))
            axis.set_ylabel(ylabel)
            axis.grid(True, alpha=0.3)
            axis.legend(loc="best")
    for axis in (axes[1, 0], axes[1, 1]):
        axis.set_xlabel("Time (ms)")
    axes[0, 0].axhline(INITIAL_INDUCTOR_CURRENT, color="black", linestyle=":", linewidth=1)
    axes[0, 1].axhline(VREF, color="black", linestyle=":", linewidth=1)
    axes[1, 0].axhline(VREF, color="black", linestyle=":", linewidth=1)
    axes[1, 1].axhline(0.0, color="black", linestyle=":", linewidth=1)
    figure.suptitle("Capacitor health pulse-response comparison")
    plot_path = output_dir / "capacitor_experiment_comparison.png"
    figure.savefig(plot_path, dpi=160)
    plt.close(figure)
    return plot_path


def write_report(output_dir: Path, results: dict[str, dict]) -> Path:
    lines = [
        "# Capacitor Perturbation Experiment Comparison",
        "",
        "## Procedure",
        "",
        f"- Initial state for every condition: `iL={INITIAL_INDUCTOR_CURRENT:.3f} A`, `vC={INITIAL_CAPACITOR_VOLTAGE:.3f} V`.",
        f"- Nominal duty: `{DUTY_NOMINAL:.9f}`; pulse duty: `{DUTY_NOMINAL + DUTY_PULSE_AMPLITUDE:.9f}`.",
        f"- Positive duty perturbation: `+{DUTY_PULSE_AMPLITUDE:.4f}` for {PULSE_DURATION * 1e3:.1f} ms, then nominal duty for {POST_PULSE_DURATION * 1e3:.1f} ms.",
        f"- Forward-Euler plant integration step: {PLANT_STEP * 1e6:.1f} µs. Total recorded duration: {(PULSE_DURATION + POST_PULSE_DURATION) * 1e3:.1f} ms.",
        "- Capacitor branch current is reconstructed as `iC = iL - vout/R`.",
        "",
        "## Initial operating-point validation",
        "",
        "At the specified state, all four ESR cases produce `vout=5 V`, `iC=0 A`, `diL/dt=0 A/s`, and `dvC/dt=0 V/s` within numerical tolerance. Therefore each run starts at a valid steady state for its own C and ESR.",
        "",
        "| Condition | C (µF) | ESR (Ω) | Initial vout (V) | Initial iC (A) | Initial diL/dt (A/s) | Initial dvC/dt (V/s) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for condition in CONDITIONS:
        initial = results[str(condition["name"])]["initial_check"]
        lines.append(
            f"| {condition['label']} | {float(condition['capacitance']) * 1e6:.1f} | {float(condition['esr']):.3f} | "
            f"{initial['initial_vout']:.9f} | {initial['initial_ic']:.3e} | "
            f"{initial['initial_di_dt']:.3e} | {initial['initial_dv_dt']:.3e} |"
        )
    lines.extend(
        [
            "",
            "## Response comparison",
            "",
            "Peak deviations are maximum absolute deviations from the initial 5 V and 0.5 A operating point over the entire 27 ms record.",
            "",
            "| Condition | Peak |vout−5 V| (V) | Peak |iL−0.5 A| (A) | Peak vout (V) | Min vout (V) | Peak iL (A) | Min iL (A) | Peak |vout−vC| (V) | Final vout (V) |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for condition in CONDITIONS:
        metric = results[str(condition["name"])]["metrics"]
        lines.append(
            f"| {condition['label']} | {metric['peak_voltage_deviation']:.6f} | "
            f"{metric['peak_current_deviation']:.6f} | {metric['peak_output_voltage']:.6f} | "
            f"{metric['minimum_output_voltage']:.6f} | {metric['peak_inductor_current']:.6f} | "
            f"{metric['minimum_inductor_current']:.6f} | {metric['peak_esr_voltage_component']:.6f} | "
            f"{metric['final_output_voltage']:.6f} |"
        )
    lines.extend(
        [
            "",
            "## Transient observations",
            "",
            "- Reduced capacitance increases the rate of capacitor-voltage change for a given capacitor current and raises the LC response frequency, so its transient is expected to evolve faster than the healthy case.",
            "- Increased ESR changes the terminal output component `vout−vC = ESR·iC` and increases damping. The peak terminal-to-ideal-capacitor voltage difference is included above as a direct response indicator.",
            "- Combined degradation contains both signatures: a faster C-dependent response and an ESR-dependent terminal component/damping change.",
            "- The simulation is an averaged CCM model and contains no switching ripple, measurement noise, quantization, sensor bandwidth, or HIL delay. These datasets validate controlled model responses, not estimator accuracy on hardware.",
            "",
            "## Generated artifacts",
            "",
            "Four condition-specific CSV files contain time, duty, inductor current, capacitor voltage, output voltage, and reconstructed capacitor current. `capacitor_experiment_comparison.png` overlays all four conditions.",
            "",
        ]
    )
    report_path = output_dir / "comparison_report.md"
    report_path.write_text("\n".join(lines), encoding="utf-8")
    return report_path


def main() -> None:
    output_dir = Path(__file__).resolve().parents[1] / "simulation_results" / "capacitor_experiments"
    output_dir.mkdir(parents=True, exist_ok=True)

    results: dict[str, dict] = {}
    for condition in CONDITIONS:
        result = run_experiment(condition)
        results[str(condition["name"])] = result
        dataset_path = output_dir / f"{condition['name']}.csv"
        write_dataset(dataset_path, result)
        metric = result["metrics"]
        print(
            f"{condition['label']}: peak |vout-5V|={metric['peak_voltage_deviation']:.6f} V, "
            f"peak |iL-0.5A|={metric['peak_current_deviation']:.6f} A, "
            f"final vout={metric['final_output_voltage']:.6f} V; saved {dataset_path}"
        )

    plot_path = write_comparison_plot(output_dir, results)
    report_path = write_report(output_dir, results)
    print(f"Comparison plot: {plot_path}")
    print(f"Comparison report: {report_path}")


if __name__ == "__main__":
    main()

