# FPGA-Based Adaptive Control and Capacitor Health Monitoring of Buck Converters

**Hardware-in-the-Loop (HIL) validation using a Xilinx Spartan-7 FPGA**

## Project overview

This project investigates FPGA-based closed-loop control of a buck converter together with online monitoring of output-capacitor health. The intended health indicators are effective capacitance (C) and equivalent series resistance (ESR). A health-aware adaptive PI controller will use the estimated condition to adjust control behaviour.

The converter plant will initially run as a computer-based model. The FPGA will implement the digital control and estimation functions, with a PC–FPGA interface providing the hardware-in-the-loop test environment.

## Objectives

1. Develop and validate a discrete-time buck-converter plant model.
2. Design a repeatable perturbation-response identification method to estimate capacitor C and ESR.
3. Implement a fixed-point PI controller and health-aware adaptation logic in RTL.
4. Generate a PWM command from the FPGA and exchange measurements/commands with the PC plant.
5. Evaluate regulation, transient response, estimation accuracy, FPGA resource use and robustness under simulated capacitor degradation.

## Target platform and constraints

| Item | Planned choice |
|---|---|
| FPGA | Xilinx Spartan-7 XC7S50-CSG324A (Boolean board) |
| FPGA clock | 100 MHz board oscillator |
| Plant | PC-based buck-converter model |
| Control | Digital PI with health-aware adaptation |
| Health estimation | Perturbation-response identification of C and ESR |
| Validation | FPGA–PC HIL |
| External hardware | Avoid unless essential |

## Initial simulation parameters

These are provisional starting values for software modelling, not final hardware specifications.

| Parameter | Initial value |
|---|---:|
| Input voltage | 12 V |
| Reference output voltage | 5 V |
| Inductance | 1 mH |
| Capacitance | 470 µF |
| Load resistance | 10 Ω |
| Switching frequency | 20 kHz |
| Initial ESR | 0.1 Ω |

## Repository structure

- `docs/` — architecture, mathematical model, decisions and progress log
- `plant_model/` — PC-side buck-converter simulation
- `rtl/` — synthesizable FPGA modules
- `testbench/` — RTL verification
- `simulation_results/` — plots and measured results
- `constraints/` — FPGA pin and timing constraints
- `reports/` — review and final project reports

## Development status

**Milestone 0 — Repository initialized.**  
**Milestone 1 — Buck-converter fundamentals and mathematical model — in progress.**

No RTL or HIL performance claims are made until the corresponding implementation and tests have been completed.

## Working principles

- Keep the plant model, estimator and controller independently testable.
- Record assumptions, units, sample times and fixed-point formats.
- Validate algorithms in software before translating them into RTL.
- Preserve reproducible tests and document measured results.
- Use Git commits to track meaningful, reviewable changes.

## License

License selection is pending. Until a license is added, all rights are reserved by the repository owner.
