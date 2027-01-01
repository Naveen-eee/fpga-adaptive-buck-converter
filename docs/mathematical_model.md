# Preliminary Buck-Converter Mathematical Model

## 1. Scope and assumptions

The first plant model will use a continuous-conduction-mode (CCM), averaged buck-converter model. This is suitable for initial control-algorithm development. A switched model can be added later to study switching ripple and validate modelling assumptions.

Assumptions for the initial averaged model:
- Ideal input source and ideal switch/diode in the first baseline.
- Constant load resistance R.
- Inductor series resistance is initially neglected.
- Capacitor ESR is introduced explicitly.
- Duty cycle d is bounded between 0 and 1.

These assumptions will be revisited as the model is validated.

## 2. Ideal averaged state equations

Let the states be inductor current iL and ideal capacitor voltage vC. For an ideal capacitor:

L · diL/dt = d · Vin − vC

C · dvC/dt = iL − vC/R

The ideal output voltage is vout = vC. At steady state for an ideal buck converter in CCM:

Vout ≈ D · Vin

where D is the steady-state duty ratio.

## 3. Capacitor ESR model

Represent the output capacitor as an ideal capacitance C in series with ESR rC. Let iC be current entering the capacitor branch. Then:

vout = vC + rC · iC

and

iC = iL − vout/R

Combining these gives:

vout = vC + rC · (iL − vout/R)

so:

vout = (vC + rC · iL) / (1 + rC/R)

The capacitor state equation remains:

C · dvC/dt = iC

This algebraic output relation captures the immediate ESR-related voltage component in the averaged model. Sign conventions must remain consistent in the implementation.

## 4. Numerical implementation

For a forward-Euler baseline with plant time step Ts:

iL[k+1] = iL[k] + (Ts/L) · (d[k] · Vin[k] − vout[k])

vC[k+1] = vC[k] + (Ts/C) · (iL[k] − vout[k]/R)

For the ESR model, compute vout[k] from the algebraic relation above and use iC[k] = iL[k] − vout[k]/R in the capacitor update.

The numerical method and time step must be checked for stability and accuracy against a smaller-step or higher-order reference simulation before being used for HIL.

## 5. Provisional baseline parameters

| Parameter | Initial value |
|---|---:|
| Vin | 12 V |
| Vref | 5 V |
| L | 1 mH |
| C | 470 µF |
| R | 10 Ω |
| Switching frequency (future switched model) | 20 kHz |
| ESR | 0.1 Ω |

These values are starting assumptions only. They are not a selected physical converter design.

## 6. Capacitor health variables

The estimator will target:
- Effective capacitance C
- Equivalent series resistance rC

A degradation test can be represented by changing C downward and rC upward from their nominal values. Health thresholds and percentage-degradation labels must be defined from the model/test plan rather than assumed to be universal.

## 7. Important modelling distinction

The averaged model does not reproduce individual switching edges or full switching ripple. It is appropriate for early control and estimator exploration, but the perturbation-response estimator must be validated against a plant model whose dynamics and measurement bandwidth can reveal the effects being estimated. If ESR cannot be identified reliably from the averaged measurements, the model and measurement strategy must be upgraded.

## 8. Next modelling tasks

1. Implement the equations in a PC simulation.
2. Verify steady-state output against D · Vin for the ideal baseline.
3. Check inductor-current and output-voltage transients.
4. Add capacitor ESR and confirm its effect.
5. Perform time-step convergence checks.
6. Define plant update rate, measurement rate and FPGA command latency.
