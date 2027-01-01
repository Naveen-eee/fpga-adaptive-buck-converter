# Development Roadmap

This roadmap is provisional and will be updated as each milestone is verified.

| Milestone | Deliverable | Exit criterion |
|---|---|---|
| M0 — Setup | Repository, scope and documentation | Repository structure and project assumptions recorded |
| M1 — Plant fundamentals | PC buck-converter model | Baseline steady-state and transient checks pass |
| M2 — Plant validation | C/ESR model and test scenarios | Parameter sweeps and time-step checks documented |
| M3 — Control baseline | Fixed-point PI algorithm | Stable regulation in software reference tests |
| M4 — Health estimation | Perturbation-response C/ESR estimator | Estimation error and valid operating range measured |
| M5 — Adaptive control | Health-aware PI adaptation | Compared against fixed-gain PI across degradation cases |
| M6 — RTL implementation | Synthesizable FPGA modules | RTL simulation agrees with reference model within defined tolerances |
| M7 — HIL interface | PC–FPGA data exchange | Repeatable closed-loop data exchange with timing measured |
| M8 — Integrated validation | End-to-end HIL tests | Nominal, degraded-capacitor and disturbance tests completed |
| M9 — Final evaluation | Results, resource report and final documentation | Reproducible evidence and project report complete |

## Engineering practices

- Use small, reviewable commits with descriptive messages.
- Keep software reference models for RTL comparison.
- Record tool versions, sample rates, numeric formats and test conditions.
- Do not mark a milestone complete without evidence.
- Preserve baseline fixed-gain PI results for comparison with adaptive control.
