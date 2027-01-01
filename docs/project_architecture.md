# Project Architecture

## System boundary

The project is an FPGA–PC hardware-in-the-loop system. The PC executes the buck-converter plant model. The Spartan-7 FPGA executes the digital control and capacitor-health estimation logic. The PC and FPGA exchange sampled plant measurements and the control command over a communication link selected and validated during implementation.

The finalized power-stage topology is a synchronous buck converter operated in forced continuous-conduction mode (CCM). Reverse inductor current is permitted; the plant and any later controller or power-stage model must not clamp inductor current to zero at light load or during transients. The initial PC plant remains an averaged CCM model.

## Functional data flow

1. The PC plant model advances the converter state using the applied duty-cycle command.
2. The plant model produces measurable signals, initially output voltage and inductor current (subject to the final interface design).
3. The FPGA receives sampled measurements and compares output voltage with its reference.
4. The FPGA PI controller calculates a duty-cycle command.
5. The FPGA health estimator processes the response to deliberately applied, bounded perturbations and estimates effective capacitance and ESR.
6. The health-aware adaptation block updates controller parameters according to validated health estimates and safety limits.
7. The duty-cycle command returns to the PC plant, closing the HIL loop.

## FPGA logical blocks

- Input capture / communication interface
- Measurement scaling and fixed-point conversion
- Voltage error calculation
- PI controller with output limiting and anti-windup
- Perturbation scheduler and response capture
- Capacitor parameter estimator
- Estimate validity and confidence checks
- Health-aware gain adaptation
- PWM command generation / duty-cycle interface
- Status and diagnostic registers

The exact partition between FPGA PWM generation and PC-side actuation will be finalized with the HIL interface. The initial HIL plant is software-based; the FPGA PWM output is therefore represented as a duty-cycle command unless a physical power stage is later added.

## PC-side blocks

- Initial averaged CCM synchronous-buck plant model; a switched model may be added later if needed
- Capacitor model including C and ESR
- Load and input-voltage configuration
- Measurement sampling and quantization
- FPGA communication and timing
- Test scenarios, logging and plotting

## Validation scenarios

- Nominal capacitor parameters
- Reduced capacitance
- Increased ESR
- Load-step disturbance
- Input-voltage variation
- Estimator convergence and invalid-estimate cases
- Controller response with adaptation enabled and disabled

## Design rules

- Keep units explicit at every interface.
- Define sample period and communication latency before closing the loop.
- Use bounded perturbations that do not violate output-voltage limits.
- Reject or freeze adaptation when estimates are invalid or insufficiently excited.
- Compare adaptive control against a fixed-gain baseline.
