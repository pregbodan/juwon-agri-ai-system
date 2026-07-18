import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)

# ── Agronomic thresholds ───────────────────────────────────────────────────────
DROUGHT_THRESHOLD      = 20.0   # % soil moisture — below this = drought alert
WATERLOGGED_THRESHOLD  = 90.0   # % soil moisture — above this = waterlogged
HEAT_STRESS_THRESHOLD  = 38.0   # °C — above this = heat stress
FROST_THRESHOLD        = 5.0    # °C — below this = frost alert
LOW_HUMIDITY_THRESHOLD = 25.0   # % — below this = low humidity alert
HIGH_HUMIDITY_THRESHOLD= 90.0   # % — above this = disease risk
LOW_LIGHT_LUX          = 500.0  # lux — below this = insufficient sunlight

# ── Dark-hours consecutive counter (simple server-side state) ─────────────────
_dark_consecutive: dict[str, int] = {}
DARK_ALERT_CONSECUTIVE = 6   # 6 readings of low light = alert (~3 min at 30s)


@dataclass
class AlertResult:
    drought:   bool = False
    heat:      bool = False
    frost:     bool = False
    dark:      bool = False
    messages:  list = None

    def __post_init__(self):
        if self.messages is None:
            self.messages = []


def evaluate_alerts(device_id: str, temperature: float, humidity: float,
                    soil_moisture: float, lux: float, ldr_digital: bool) -> AlertResult:
    """
    Evaluate sensor readings against agronomic thresholds.
    Returns AlertResult with boolean flags and human-readable messages.
    """
    result = AlertResult()

    # Drought / waterlogged
    if soil_moisture < DROUGHT_THRESHOLD:
        result.drought = True
        result.messages.append(
            f"⚠️ Drought risk: soil moisture at {soil_moisture:.1f}% "
            f"(threshold: {DROUGHT_THRESHOLD}%). Irrigate soon."
        )
    elif soil_moisture > WATERLOGGED_THRESHOLD:
        result.messages.append(
            f"💧 Waterlogging risk: soil moisture at {soil_moisture:.1f}%. "
            "Check drainage."
        )

    # Heat stress
    if temperature > HEAT_STRESS_THRESHOLD:
        result.heat = True
        result.messages.append(
            f"🌡️ Heat stress: temperature at {temperature:.1f}°C "
            f"(threshold: {HEAT_STRESS_THRESHOLD}°C). Consider shade nets."
        )

    # Frost
    if temperature < FROST_THRESHOLD:
        result.frost = True
        result.messages.append(
            f"❄️ Frost risk: temperature at {temperature:.1f}°C. "
            "Protect sensitive crops immediately."
        )

    # Humidity alerts
    if humidity < LOW_HUMIDITY_THRESHOLD:
        result.messages.append(
            f"💨 Low humidity: {humidity:.1f}%. Increase irrigation frequency."
        )
    elif humidity > HIGH_HUMIDITY_THRESHOLD:
        result.messages.append(
            f"🌫️ High humidity: {humidity:.1f}%. Monitor for fungal disease."
        )

    # Low-light / dark alert (persistent)
    if lux < LOW_LIGHT_LUX or not ldr_digital:
        _dark_consecutive[device_id] = _dark_consecutive.get(device_id, 0) + 1
    else:
        _dark_consecutive[device_id] = 0

    if _dark_consecutive.get(device_id, 0) >= DARK_ALERT_CONSECUTIVE:
        result.dark = True
        result.messages.append(
            f"☁️ Extended low light: {lux:.0f} lux for "
            f"{_dark_consecutive[device_id]} consecutive readings. "
            "Check for crop shade or heavy overcast."
        )

    if result.messages:
        logger.info("[ALERT] Device %s — %d alert(s)", device_id, len(result.messages))

    return result


def get_agronomic_advice(temperature: float, humidity: float,
                          soil_moisture: float, lux: float) -> str:
    """Generate a brief agronomic note based on current readings."""
    notes = []

    if 20 <= soil_moisture <= 60:
        notes.append("Soil moisture is in the optimal range.")
    elif soil_moisture < 20:
        notes.append("Soil is critically dry — irrigate as soon as possible.")
    else:
        notes.append("Soil is moist — hold off on irrigation.")

    if 20 <= temperature <= 30:
        notes.append("Temperature is ideal for most tropical crops.")
    elif temperature > 35:
        notes.append("High temperature — reduce stress by irrigating early morning.")

    if lux > 20000:
        notes.append("Good sunlight — optimal for photosynthesis.")
    elif lux < 1000:
        notes.append("Low light — growth may be slower than usual.")

    return " ".join(notes) if notes else "Conditions normal."
