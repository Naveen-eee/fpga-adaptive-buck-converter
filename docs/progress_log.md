# Project Progress Log

## 2027-01-01 — Day 1

### Completed
- Confirmed project title and scope.
- Confirmed target FPGA: Xilinx Spartan-7 XC7S50-CSG324A Boolean board.
- Confirmed 100 MHz board oscillator as the FPGA clock source.
- Confirmed PC-based buck-converter plant and FPGA–PC HIL direction.
- Confirmed capacitor health targets: effective capacitance and ESR.
- Confirmed perturbation-response identification as the planned estimation approach.
- Confirmed health-aware adaptive PI control as the planned control approach.
- Created the public GitHub repository and added the initial README.
- Added preliminary architecture and mathematical-model documentation.

### Current status
- Buck-converter fundamentals and preliminary averaged equations documented.
- No plant simulation, RTL implementation, estimator validation or HIL test has yet been completed.

### Open decisions
- Python plant-model framework and numerical solver.
- Averaged versus switched plant-model fidelity for estimator validation.
- FPGA–PC communication transport and packet format.
- FPGA control/estimator sample period and fixed-point formats.
- Exact perturbation waveform, amplitude, duration and safety limits.
- Estimator algorithm and confidence/validity criteria.

### Next actions
1. Confirm the PC simulation environment.
2. Implement the ideal averaged buck model.
3. Verify steady-state and transient behaviour.
4. Add capacitor ESR and prepare parameter-sweep tests.
