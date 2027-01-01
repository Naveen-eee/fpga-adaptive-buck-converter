# Capacitor Perturbation Experiment Comparison

## Procedure

- Initial state for every condition: `iL=0.500 A`, `vC=5.000 V`.
- Nominal duty: `0.416666667`; pulse duty: `0.419166667`.
- Positive duty perturbation: `+0.0025` for 2.0 ms, then nominal duty for 25.0 ms.
- Forward-Euler plant integration step: 1.0 µs. Total recorded duration: 27.0 ms.
- Capacitor branch current is reconstructed as `iC = iL - vout/R`.

## Initial operating-point validation

At the specified state, all four ESR cases produce `vout=5 V`, `iC=0 A`, `diL/dt=0 A/s`, and `dvC/dt=0 V/s` within numerical tolerance. Therefore each run starts at a valid steady state for its own C and ESR.

| Condition | C (µF) | ESR (Ω) | Initial vout (V) | Initial iC (A) | Initial diL/dt (A/s) | Initial dvC/dt (V/s) |
|---|---:|---:|---:|---:|---:|---:|
| Healthy | 470.0 | 0.100 | 5.000000000 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| Reduced capacitance | 376.0 | 0.100 | 5.000000000 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| Increased ESR | 470.0 | 0.200 | 5.000000000 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| Combined degradation | 376.0 | 0.200 | 5.000000000 | 0.000e+00 | 0.000e+00 | 0.000e+00 |

## Response comparison

Peak deviations are maximum absolute deviations from the initial 5 V and 0.5 A operating point over the entire 27 ms record.

| Condition | Peak |vout−5 V| (V) | Peak |iL−0.5 A| (A) | Peak vout (V) | Min vout (V) | Peak iL (A) | Min iL (A) | Peak |vout−vC| (V) | Final vout (V) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Healthy | 0.051171 | 0.029484 | 5.051171 | 4.963387 | 0.521096 | 0.470516 | 0.002980 | 4.999790 |
| Reduced capacitance | 0.051171 | 0.026144 | 5.051171 | 4.963947 | 0.518416 | 0.473856 | 0.002649 | 4.999512 |
| Increased ESR | 0.049245 | 0.026805 | 5.049245 | 4.968346 | 0.519477 | 0.473195 | 0.005418 | 4.999849 |
| Combined degradation | 0.049341 | 0.024056 | 5.049341 | 4.968293 | 0.517674 | 0.475944 | 0.004875 | 4.999892 |

## Transient observations

- Reduced capacitance increases the rate of capacitor-voltage change for a given capacitor current and raises the LC response frequency, so its transient is expected to evolve faster than the healthy case.
- Increased ESR changes the terminal output component `vout−vC = ESR·iC` and increases damping. The peak terminal-to-ideal-capacitor voltage difference is included above as a direct response indicator.
- Combined degradation contains both signatures: a faster C-dependent response and an ESR-dependent terminal component/damping change.
- The simulation is an averaged CCM model and contains no switching ripple, measurement noise, quantization, sensor bandwidth, or HIL delay. These datasets validate controlled model responses, not estimator accuracy on hardware.

## Generated artifacts

Four condition-specific CSV files contain time, duty, inductor current, capacitor voltage, output voltage, and reconstructed capacitor current. `capacitor_experiment_comparison.png` overlays all four conditions.
