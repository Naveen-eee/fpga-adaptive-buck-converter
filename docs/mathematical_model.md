# Preliminary Buck-Converter Mathematical Model

## 1. Scope and assumptions

The finalized topology is a synchronous buck converter operated in forced continuous-conduction mode (CCM). Reverse inductor current is permitted, including at light load and during transients; the model must not clamp `iL` to zero. The initial PC plant is an averaged CCM model intended for early control and estimator development. A switched model may be added later to study switching ripple and validate assumptions that an averaged model cannot represent.

Assumptions for this baseline:
- The input source is ideal and constant over a plant integration step.
- The synchronous switch pair is ideal; the averaged switch-node voltage is `d * Vin`. The synchronous stage can conduct in either inductor-current direction.
- The inductor has inductance `L` and no series resistance.
- The load is a constant resistor `R` connected across the output.
- The output capacitor is an ideal capacitance `C` in series with ESR `rC`.
- The converter is in forced CCM, including when inductor current is negative, and the averaged duty ratio `d` is bounded from 0 to 1.
- Capacitor ESR is constant and frequency independent in this model.

These are modeling assumptions, not claims about a physical converter. Losses, parasitics, sensor effects, and switching transitions are not represented. The continuous averaged equations allow `iL` to cross zero and become negative; no diode-like zero-current clamp is included.

## 2. State equations

Let `iL` be inductor current and `vC` the voltage across the ideal capacitor element. Let `iC` be current entering the capacitor branch and `vout` the load terminal voltage. KCL gives:

```text
iL = iC + vout/R
C * dvC/dt = iC
```

For an ideal capacitor (`rC = 0`), `vout = vC`, so:

```text
L * diL/dt = d * Vin - vC
C * dvC/dt = iL - vC/R
```

With capacitor ESR, the capacitor branch relation is:

```text
vout = vC + rC * iC
iC = iL - vout/R
```

Substituting the current relation into the voltage relation and collecting `vout` terms gives:

```text
vout * (1 + rC/R) = vC + rC * iL
vout = (vC + rC * iL) / (1 + rC/R)
     = (R * vC + R * rC * iL) / (R + rC)
```

The inductor sees the output terminal voltage. Therefore the ESR-inclusive state equations are:

```text
L * diL/dt = d * Vin - vout
C * dvC/dt = iC = iL - vout/R
```

The sign convention is positive `iL` into the output node and positive `iC` into the capacitor branch. ESR creates an immediate output-voltage component; it does not change the capacitor's charge-state relation.

## 3. Steady-state operating point

At steady state, `dvC/dt = 0`, so `iC = 0`. Thus `iL = vout/R`, `vC = vout`, and there is no DC voltage drop across ESR. Inductor volt-second balance gives `d * Vin = vout`. For the provisional parameters:

| Quantity | Calculation | Nominal result |
|---|---|---:|
| Input voltage | Given | 12 V |
| Reference/output voltage | Given | 5 V |
| Required duty ratio | `D = Vout/Vin = 5/12` | 0.4167 (41.67%) |
| Load/inductor current | `IL = Vout/R = 5/10` | 0.5 A |
| Capacitor current | Steady state | 0 A |
| Capacitor voltage | `vC = vout` at `iC = 0` | 5 V |
| ESR voltage drop | `rC * iC = 0.1 * 0` | 0 V |

The nominal point is within the duty bounds. `L`, `C`, and ESR affect transient behavior but not this idealized DC operating point. With `L = 1 mH`, `C = 470 uF`, and `R = 10 ohm`, the ideal LC natural frequency is `1/(2*pi*sqrt(L*C))`, approximately 232 Hz. At 20 kHz, the ideal CCM inductor ripple estimate is `((Vin - Vout) * D)/(L * fs)`, approximately 0.146 A peak-to-peak; its half-ripple boundary estimate is about 0.073 A, below the nominal 0.5 A load current.

## 4. Forward-Euler discretization

For plant integration step `Tplant`, explicit forward Euler evaluates the derivatives using the current state and current input sample:

```text
vout[k] = (vC[k] + rC * iL[k]) / (1 + rC/R)
iC[k]   = iL[k] - vout[k]/R
iL[k+1] = iL[k] + (Tplant/L) * (d[k] * Vin[k] - vout[k])
vC[k+1] = vC[k] + (Tplant/C) * iC[k]
```

For the ideal-capacitor baseline, use `vout[k] = vC[k]` and `iC[k] = iL[k] - vC[k]/R`. Inputs are assumed held constant over each integration step. Both state updates use values computed from the same old state; this is explicit, not implicit, Euler.

Initial plant-step convergence values are:

```text
Tplant = 10, 5, 2.5, and 1 microsecond
```

Compare steady-state values and transient metrics across these runs, and continue reducing the step if results have not converged. Explicit Euler stability is not sufficient evidence of accuracy. For the nominal ESR-inclusive linearized model, the approximate continuous poles are `-154.7 +/- j*1443 s^-1`, yielding a theoretical Euler stability ceiling near 147 microseconds. This ceiling is only a stability bound; it is far too loose to serve as an accuracy target. The listed smaller steps resolve the LC response better and provide a convergence sweep.

## 5. Timing terms for implementation

These three intervals have different purposes and must be specified separately:

- **Plant integration step (`Tplant`)**: how often the PC numerical solver advances its internal plant states. It controls numerical accuracy and computational cost.
- **FPGA control sample period (`Tctrl`)**: how often the FPGA samples measurements and updates the controller/estimator. It is not implied by the 100 MHz FPGA clock; that clock is the RTL timing reference.
- **HIL communication interval (`Thil`)**: how often measurements and duty commands are exchanged between PC and FPGA. It also introduces transport and scheduling latency. It may differ from both `Tplant` and `Tctrl`.

The implementation must define how values are held or interpolated between these events and account for end-to-end delay in closed-loop stability and estimator timing. No value for `Tctrl` or `Thil` is selected here.

## 6. Capacitor health estimation and observability

The estimation targets are effective capacitance `C` and ESR `rC`. A degradation sweep can reduce `C` and increase `rC`; labels and thresholds must be defined by the experiment rather than treated as universal health boundaries.

In this model, `C` affects the rate of change of `vC`, while ESR contributes the algebraic term relating `vout`, `vC`, and `iL`. In principle, informative transients can expose both parameters. Reliable separate estimation is not guaranteed: it depends on perturbation shape and amplitude, operating point, available measurements, sample rate and bandwidth, quantization/noise, and model accuracy. The architecture currently treats output voltage and inductor current as candidate measurements; the final signal set and timing remain to be selected.

The averaged model omits individual switching edges and ripple. It can be used for initial identifiability and estimator exploration when the intended estimator uses averaged response, but it cannot validate an estimator that depends on switching ripple or fast edge response. Test whether `C` and ESR can be distinguished using the actual planned signals and realistic measurement limitations. If not, consider a switched or more detailed plant and adequate measurement bandwidth. Report the excitation, operating range, sampling, noise assumptions, and parameter error with estimator results.

## 7. Limitations and validation requirements

- The model represents forced CCM and permits negative `iL`; it does not model diode-emulation or discontinuous-conduction operation. Confirm that any later synchronous power-stage implementation and its protection/control logic also permit reverse current over the intended operating range.
- Ideal switch/diode and zero inductor resistance omit conduction losses and predict an optimistic DC duty relation for real hardware.
- Constant `R`, `Vin`, and ESR omit load/input dynamics and frequency-dependent capacitor behavior.
- Sensor dynamics, measurement noise/quantization, communication delay, and FPGA update behavior are outside the plant equations.
- The averaged model cannot reproduce switching ripple. The provisional 20 kHz value is a future switched-model parameter, not a switching waveform in this averaged model.
- Forward Euler can add numerical damping and phase error. Validate by convergence against smaller steps or a suitable higher-order reference.

Before HIL use, verify steady state and transients, confirm numerical convergence, and define `Tplant`, `Tctrl`, `Thil`, measurement bandwidth, and communication latency. Keep plant, estimator, and controller sample-time assumptions explicit.

## 8. Modeling sequence

1. Implement the averaged baseline and verify the nominal steady state.
2. Check inductor-current and output-voltage transients and Euler-step convergence.
3. Include ESR and confirm its transient effect and parameter identifiability.
4. Sweep load, input voltage, capacitance, and ESR over the intended operating range.
5. Upgrade plant fidelity if the estimation method requires ripple or edge information.
6. Define plant integration, FPGA control, measurement, and HIL communication timing before closing the loop.
