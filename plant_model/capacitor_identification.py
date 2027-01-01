"""Offline windowed integral least-squares identification of C and ESR."""

import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

try:  # Support both direct execution and package-style imports.
    from .parameters import LOAD_RESISTANCE
except ImportError:  # pragma: no cover - used by direct script execution
    from parameters import LOAD_RESISTANCE


DATA_DIR = Path(__file__).resolve().parents[1] / "simulation_results" / "capacitor_experiments"
WINDOW_DURATION = 1e-3
WINDOW_HOP = 0.25e-3
MIN_COLUMN_EXCITATION_FRACTION = 0.02
MAX_SCALED_CONDITION = 1e3

CONDITIONS = (
    {"name": "healthy", "label": "Healthy", "actual_c": 470e-6, "actual_esr": 0.1},
    {"name": "reduced_capacitance", "label": "Reduced capacitance", "actual_c": 376e-6, "actual_esr": 0.1},
    {"name": "increased_esr", "label": "Increased ESR", "actual_c": 470e-6, "actual_esr": 0.2},
    {"name": "combined_degradation", "label": "Combined degradation", "actual_c": 376e-6, "actual_esr": 0.2},
)


def load_dataset(path: Path) -> dict[str, np.ndarray]:
    data = np.genfromtxt(path, delimiter=",", names=True, dtype=float, encoding="utf-8")
    required = (
        "time_s",
        "inductor_current_A",
        "output_voltage_V",
        "capacitor_current_A",
    )
    if data.size < 2 or any(name not in data.dtype.names for name in required):
        raise ValueError(f"{path.name} is missing required columns or samples")
    result = {name: np.asarray(data[name], dtype=float) for name in required}
    if any(not np.isfinite(values).all() for values in result.values()):
        raise ValueError(f"{path.name} contains non-finite measurement values")
    dt_values = np.diff(result["time_s"])
    dt = float(np.median(dt_values))
    if dt <= 0 or not np.allclose(dt_values, dt, rtol=1e-8, atol=1e-12):
        raise ValueError(f"{path.name} does not have a uniform increasing time base")

    # Reconstruct iC from the specified measured signals and known load.
    result["capacitor_current_A"] = (
        result["inductor_current_A"] - result["output_voltage_V"] / LOAD_RESISTANCE
    )
    result["dt_s"] = np.asarray([dt])
    return result


def make_window_regressors(data: dict[str, np.ndarray]) -> dict[str, np.ndarray | int | float]:
    time = data["time_s"]
    vout = data["output_voltage_V"]
    ic = data["capacitor_current_A"]
    dt = float(data["dt_s"][0])
    window_samples = int(round(WINDOW_DURATION / dt))
    hop_samples = int(round(WINDOW_HOP / dt))
    if window_samples < 2 or hop_samples < 1:
        raise ValueError("window duration/hop are too small for the dataset sample period")

    starts = np.arange(0, time.size - window_samples, hop_samples, dtype=int)
    ends = starts + window_samples
    delta_vout = vout[ends] - vout[starts]
    delta_ic = ic[ends] - ic[starts]

    # Match explicit Euler: each interval advances vC from iC[k] at the
    # left endpoint, so the corresponding discrete charge is dt * sum(iC[k]).
    charge = np.asarray(
        [dt * np.sum(ic[start:end]) for start, end in zip(starts, ends)],
        dtype=float,
    )
    design = np.column_stack((delta_vout, -delta_ic))

    max_delta_v = float(np.max(np.abs(delta_vout))) if delta_vout.size else 0.0
    max_delta_i = float(np.max(np.abs(delta_ic))) if delta_ic.size else 0.0
    informative = (np.abs(delta_vout) >= MIN_COLUMN_EXCITATION_FRACTION * max_delta_v) & (
        np.abs(delta_ic) >= MIN_COLUMN_EXCITATION_FRACTION * max_delta_i
    )
    kept_design = design[informative]
    kept_charge = charge[informative]
    if kept_design.shape[0] < 2:
        raise ValueError("fewer than two informative windows; C and ESR cannot be jointly fit")

    column_norms = np.linalg.norm(kept_design, axis=0)
    if np.any(column_norms == 0):
        raise ValueError("a regression parameter has no excitation in retained windows")
    scaled_design = kept_design / column_norms
    scaled_condition = float(np.linalg.cond(scaled_design))
    raw_condition = float(np.linalg.cond(kept_design))
    rank = int(np.linalg.matrix_rank(scaled_design))
    identifiable = rank == 2 and np.isfinite(scaled_condition) and scaled_condition <= MAX_SCALED_CONDITION

    if identifiable:
        # Solving in normalized coordinates improves numerical scaling without
        # constraining or substituting the estimates with known values.
        gamma, _, _, _ = np.linalg.lstsq(scaled_design, kept_charge, rcond=None)
        theta = gamma / column_norms
        c_est = float(theta[0])
        esr_c_est = float(theta[1])
        esr_est = esr_c_est / c_est if c_est != 0 else float("nan")
    else:
        c_est = esr_c_est = esr_est = float("nan")

    return {
        "starts": starts,
        "ends": ends,
        "delta_vout": delta_vout,
        "delta_ic": delta_ic,
        "charge": charge,
        "design": design,
        "informative": informative,
        "accepted_design": kept_design,
        "accepted_charge": kept_charge,
        "raw_condition": raw_condition,
        "scaled_condition": scaled_condition,
        "rank": rank,
        "identifiable": identifiable,
        "c_est": c_est,
        "esr_c_est": esr_c_est,
        "esr_est": esr_est,
        "window_samples": window_samples,
        "hop_samples": hop_samples,
    }


def parameter_error(estimate: float, actual: float) -> tuple[float, float]:
    if not np.isfinite(estimate):
        return float("nan"), float("nan")
    absolute = abs(estimate - actual)
    return absolute, absolute / abs(actual) * 100.0


def identify_condition(condition: dict[str, float | str]) -> dict:
    path = DATA_DIR / f"{condition['name']}.csv"
    data = load_dataset(path)
    fit = make_window_regressors(data)
    c_abs_error, c_percent_error = parameter_error(fit["c_est"], float(condition["actual_c"]))
    esr_abs_error, esr_percent_error = parameter_error(fit["esr_est"], float(condition["actual_esr"]))
    fit.update(
        {
            "data": data,
            "condition": condition,
            "c_abs_error": c_abs_error,
            "c_percent_error": c_percent_error,
            "esr_abs_error": esr_abs_error,
            "esr_percent_error": esr_percent_error,
            "accepted_windows": int(np.count_nonzero(fit["informative"])),
            "rejected_windows": int(fit["informative"].size - np.count_nonzero(fit["informative"])),
        }
    )
    return fit


def write_window_diagnostics(path: Path, results: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(
            [
                "condition",
                "window_start_s",
                "window_end_s",
                "delta_vout_V",
                "delta_ic_A",
                "charge_C",
                "accepted_for_fit",
                "rejection_reason",
            ]
        )
        for result in results:
            data = result["data"]
            fit = result
            for index, (start, end) in enumerate(zip(fit["starts"], fit["ends"])):
                accepted = bool(fit["informative"][index])
                reason = "" if accepted else "weak excitation in one or both regressor columns"
                writer.writerow(
                    [
                        fit["condition"]["name"],
                        f"{data['time_s'][start]:.9g}",
                        f"{data['time_s'][end]:.9g}",
                        f"{fit['delta_vout'][index]:.12g}",
                        f"{fit['delta_ic'][index]:.12g}",
                        f"{fit['charge'][index]:.12g}",
                        accepted,
                        reason,
                    ]
                )


def write_parameter_plot(output_path: Path, results: list[dict]) -> None:
    labels = [str(result["condition"]["label"]) for result in results]
    x = np.arange(len(results))
    width = 0.36
    actual_c = np.asarray([float(result["condition"]["actual_c"]) * 1e6 for result in results])
    estimated_c = np.asarray([float(result["c_est"]) * 1e6 for result in results])
    actual_esr = np.asarray([float(result["condition"]["actual_esr"]) for result in results])
    estimated_esr = np.asarray([float(result["esr_est"]) for result in results])

    figure, axes = plt.subplots(1, 2, figsize=(12, 5), constrained_layout=True)
    axes[0].bar(x - width / 2, actual_c, width, label="Actual")
    axes[0].bar(x + width / 2, estimated_c, width, label="Estimated")
    axes[0].set_ylabel("Capacitance (µF)")
    axes[0].set_title("Capacitance")
    axes[1].bar(x - width / 2, actual_esr, width, label="Actual")
    axes[1].bar(x + width / 2, estimated_esr, width, label="Estimated")
    axes[1].set_ylabel("ESR (Ω)")
    axes[1].set_title("Equivalent series resistance")
    for axis in axes:
        axis.set_xticks(x, labels, rotation=18, ha="right")
        axis.grid(True, axis="y", alpha=0.3)
        axis.legend()
    figure.suptitle("Windowed integral least-squares identification")
    figure.savefig(output_path, dpi=160)
    plt.close(figure)


def write_report(path: Path, results: list[dict]) -> None:
    lines = [
        "# Offline Capacitor Parameter Identification",
        "",
        "## Method",
        "",
        "For each CSV, `iC` is reconstructed from `iL - vout/R`. The dataset is partitioned into 1.0 ms windows with a 0.25 ms hop. Window charge uses the left-rectangle integration rule, matching the plant's explicit forward-Euler capacitor update.",
        "",
        "```text",
        "q_j = C * Delta_vout_j - (ESR*C) * Delta_iC_j",
        "X_j = [Delta_vout_j, -Delta_iC_j]",
        "theta = [C, ESR*C]",
        "C_est = theta_1; ESR_est = theta_2 / theta_1",
        "```",
        "",
        f"Window rows are omitted when either regressor magnitude is below {MIN_COLUMN_EXCITATION_FRACTION:.0%} of its largest window value for that dataset. Estimates are flagged as not identifiable if the retained matrix is rank deficient or its column-normalized condition number exceeds {MAX_SCALED_CONDITION:.0f}.",
        "The raw condition number is also shown, but depends on the units and scaling of voltage and current. The column-normalized condition number is the primary collinearity check.",
        "",
        "## Results",
        "",
        "| Condition | Actual C (µF) | Estimated C (µF) | C absolute error (µF) | C error (%) | Actual ESR (Ω) | Estimated ESR (Ω) | ESR absolute error (Ω) | ESR error (%) | Accepted / total windows | Raw cond(X) | Scaled cond(X) | Status |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for result in results:
        c_est = float(result["c_est"])
        esr_est = float(result["esr_est"])
        c_actual = float(result["condition"]["actual_c"])
        esr_actual = float(result["condition"]["actual_esr"])
        status = "identifiable" if result["identifiable"] else "ILL-CONDITIONED / rejected"
        lines.append(
            f"| {result['condition']['label']} | {c_actual * 1e6:.3f} | {c_est * 1e6:.6f} | "
            f"{float(result['c_abs_error']) * 1e6:.6f} | {float(result['c_percent_error']):.6f} | "
            f"{esr_actual:.6f} | {esr_est:.8f} | {float(result['esr_abs_error']):.8f} | "
            f"{float(result['esr_percent_error']):.6f} | {result['accepted_windows']} / {result['informative'].size} | "
            f"{float(result['raw_condition']):.4g} | {float(result['scaled_condition']):.4g} | {status} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation and limitations",
            "",
            "These data were generated by the same ideal averaged plant equations used by this identification method, with no added measurement noise, quantization, sensor dynamics, or parameter mismatch. Close estimates therefore demonstrate numerical consistency on this synthetic model, not independent validation on hardware or real capacitor data.",
            "",
            "Overlapping windows are correlated; the reported least-squares fit and condition number do not represent independent statistical samples. Weak-excitation windows are excluded, and the diagnostics CSV records every window and its inclusion status. A small condition number indicates regressor independence for these data, but does not prove robustness to noise, load uncertainty, timing error, or model mismatch.",
            "",
            "No estimates are clipped, projected, or replaced with the known values. Ill-conditioned datasets retain NaN estimates and are flagged in the table.",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    results = [identify_condition(condition) for condition in CONDITIONS]
    diagnostics_path = DATA_DIR / "identification_windows.csv"
    plot_path = DATA_DIR / "identification_comparison.png"
    report_path = DATA_DIR / "identification_report.md"
    write_window_diagnostics(diagnostics_path, results)
    write_parameter_plot(plot_path, results)
    write_report(report_path, results)

    print("Windowed integral least-squares results:")
    for result in results:
        condition = result["condition"]
        print(
            f"{condition['label']}: C={float(result['c_est']) * 1e6:.6f} uF "
            f"(error {float(result['c_percent_error']):.6f}%), "
            f"ESR={float(result['esr_est']):.8f} ohm "
            f"(error {float(result['esr_percent_error']):.6f}%), "
            f"windows={result['accepted_windows']}/{result['informative'].size}, "
            f"cond_scaled={float(result['scaled_condition']):.5g}, "
            f"status={'identifiable' if result['identifiable'] else 'ILL-CONDITIONED'}"
        )
    print(f"Report: {report_path}")
    print(f"Parameter plot: {plot_path}")
    print(f"Window diagnostics: {diagnostics_path}")


if __name__ == "__main__":
    main()

