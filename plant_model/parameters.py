"""Nominal parameters for the averaged buck-converter plant."""

VIN = 12.0  # Input voltage [V]
VREF = 5.0  # Output reference voltage [V]
INDUCTANCE = 1e-3  # Inductance [H]
CAPACITANCE = 470e-6  # Capacitance [F]
LOAD_RESISTANCE = 10.0  # Load resistance [ohm]
CAPACITOR_ESR = 0.1  # Capacitor equivalent series resistance [ohm]
INITIAL_DUTY = VREF / VIN
PLANT_TIME_STEP = 1e-6  # PC plant integration step [s]
