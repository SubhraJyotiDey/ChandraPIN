"""
ChandraPIN Framework - Asymmetric Telemetry Bitmask Component
Separates permanent celestial constants from path-dependent kinematic variables.
"""
import math
from typing import Dict


class AsymmetricTelemetryFrame:
    # HIGH-1: Valid range constants for input validation
    _SOLAR_SCORE_MIN: float = 0.0
    _SOLAR_SCORE_MAX: float = 1.0
    _FRICTION_MIN: float = 0.0
    _FRICTION_MAX: float = 15.0

    def __init__(self, coordinate_pin: str, permanent_solar_score: float):
        self.coordinate_pin = coordinate_pin

        # HIGH-1: Bounds validation on solar score
        if not math.isfinite(permanent_solar_score):
            raise ValueError(
                f"Solar score must be a finite number, got {permanent_solar_score}"
            )
        if not (self._SOLAR_SCORE_MIN <= permanent_solar_score <= self._SOLAR_SCORE_MAX):
            raise ValueError(
                f"Solar score {permanent_solar_score} out of valid range "
                f"[{self._SOLAR_SCORE_MIN}, {self._SOLAR_SCORE_MAX}]"
            )

        # Permanent Solar Constancy Layer (0.0 to 1.0, set centrally via orbital telemetry)
        self._solar_reach_weight = float(permanent_solar_score)

        # Variable Path Traversability Layer (Clockwise Directional Multipliers)
        # 0=12 o'clock, 1=2 o'clock, 2=4 o'clock, 3=6 o'clock, 4=8 o'clock, 5=10 o'clock
        self.path_traversability_weights: Dict[int, float] = {i: 1.0 for i in range(6)}

    # HIGH-2: Public getter to replace direct private attribute access
    def get_solar_reach(self) -> float:
        """Returns the permanent solar reach weight score [0.0, 1.0]."""
        return self._solar_reach_weight

    def update_heading_cost(self, ingress_direction: int, friction_multiplier: float):
        """Updates specific directional difficulties live based on sensor readouts."""
        # HIGH-1: Bounds validation on friction multiplier
        if not math.isfinite(friction_multiplier):
            raise ValueError(
                f"Friction multiplier must be a finite number, got {friction_multiplier}"
            )
        if not (self._FRICTION_MIN <= friction_multiplier <= self._FRICTION_MAX):
            raise ValueError(
                f"Friction multiplier {friction_multiplier} out of valid range "
                f"[{self._FRICTION_MIN}, {self._FRICTION_MAX}]"
            )
        if ingress_direction not in self.path_traversability_weights:
            raise ValueError(
                f"Invalid ingress direction {ingress_direction}. Must be in [0, 5]."
            )
        self.path_traversability_weights[ingress_direction] = float(friction_multiplier)

    def compile_telemetry_byte(self, current_heading: int) -> int:
        """
        Compresses spatial weights into a single 8-bit telemetry byte.
        Bits [7:4] -> Variable Traversability Cost (0-15 scale)
        Bits [3:0] -> Permanent Solar Reach Score (0-15 scale)
        """
        trav_cost = self.path_traversability_weights.get(current_heading, 1.0)
        trav_nibble = min(15, max(0, round(trav_cost)))
        solar_nibble = min(15, max(0, round(self._solar_reach_weight * 15)))

        return (trav_nibble << 4) | solar_nibble
