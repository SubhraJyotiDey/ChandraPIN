"""
ChandraPIN Framework - Asymmetric Presentation Engine
Controls the dual presentation pipeline for machine logic vs. human crew members.
"""
from .weights import AsymmetricTelemetryFrame


class DualPresentationEngine:
    @staticmethod
    def FormatHumanHud(hex_token: str, telemetry: AsymmetricTelemetryFrame, heading: int) -> str:
        """Truncates data fields down to Level 6 (~25m scale) to eliminate crew fatigue."""
        # HIGH-3: Guard against malformed input
        string_segments = hex_token.split("-")
        if len(string_segments) < 2:
            raise ValueError(
                f"Malformed ChandraPIN token '{hex_token}'. Expected format XXX-XXX-XXX-XXX."
            )

        # Extract macro-zone parent cell
        human_zone = f"{string_segments[0]}-{string_segments[1]}"

        # Parse metric states to simple words
        current_cost = telemetry.path_traversability_weights.get(heading, 1.0)
        slope_state = "SAFE" if current_cost < 2.5 else "STEEP"
        # HIGH-2: Use public getter instead of private attribute
        solar_state = "SUNLIGHT" if telemetry.get_solar_reach() > 0.5 else "SHADOW"

        return f"ZONE: {human_zone} | [{slope_state} / {solar_state}] | DIRECTION REF: {heading}"
