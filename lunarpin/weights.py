"""
LunarPIN Framework - Asymmetric Telemetry Bitmask Component
Separates permanent celestial constants from path-dependent kinematic variables.
"""
from typing import Dict, Any

class AsymmetricTelemetryFrame:
    def __init__(self, coordinate_pin: str, permanent_solar_score: float):
        self.coordinate_pin = coordinate_pin
        
        # Permanent Solar Constancy Layer (0.0 to 1.0, set centrally via orbital telemetry)
        self._solar_reach_weight = float(permanent_solar_score)
        
        # Variable Path Traversability Layer (Clockwise Directional Multipliers)
        # 0=12 o'clock, 1=2 o'clock, 2=4 o'clock, 3=6 o'clock, 4=8 o'clock, 5=10 o'clock
        self.path_traversability_weights: Dict[int, float] = {i: 1.0 for i in range(6)}

    def update_heading_cost(self, ingress_direction: int, friction_multiplier: float):
        """Updates specific directional difficulties live based on sensor readouts."""
        if ingress_direction in self.path_traversability_weights:
            self.path_traversability_weights[ingress_direction] = float(friction_multiplier)

    def compile_telemetry_byte(self, current_heading: int) -> int:
        """
        Compresses spatial weights into a single 8-bit telemetry byte.
        Bits [7:4] -> Variable Traversability Cost (0-15 scale)
        Bits [3:0] -> Permanent Solar Reach Score (0-15 scale)
        """
        trav_cost = self.path_traversability_weights.get(current_heading, 1.0)
        trav_nibble = min(15, max(0, int(trav_cost)))
        solar_nibble = min(15, max(0, int(self._solar_reach_weight * 15)))
        
        return (trav_nibble << 4) | solar_nibble
