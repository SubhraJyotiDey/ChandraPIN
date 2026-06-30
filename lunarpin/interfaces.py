"""
LunarPIN Framework - Asymmetric Presentation Engine
Controls the dual presentation pipeline for machine logic vs. human crew members.
"""
from .weights import AsymmetricTelemetryFrame

class DualPresentationEngine:
    @staticmethod
    def FormatHumanHud(hex_token: str, telemetry: AsymmetricTelemetryFrame, heading: int) -> str:
        """Truncates data fields down to Level 6 (~25m scale) to eliminate crew fatigue."""
        string_segments = hex_token.split("-")
        # Extract macro-zone parent cell
        human_zone = f"{string_segments[0]}-{string_segments[1]}"
        
        # Parse metric states to simple words
        current_cost = telemetry.path_traversability_weights.get(heading, 1.0)
        slope_state = "SAFE" if current_cost < 2.5 else "STEEP"
        solar_state = "SUNLIGHT" if telemetry._solar_reach_weight > 0.5 else "SHADOW"
        
        return f"ZONE: {human_zone} | [{slope_state} / {solar_state}] | DIRECTION REF: {heading}"
