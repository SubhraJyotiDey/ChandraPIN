"""
LunarPIN Framework - Central Control State Registry
Maintains the master global graph and packages regional sync broadcasts.
"""
import datetime
from typing import Dict, Any

class LunarCentralRegistry:
    def __init__(self):
        # Global Master Registry Mapping: { hex_id: { "solar": float, "history": dict } }
        self.master_solar_map: Dict[str, float] = {}

    def seed_permanent_solar_reach(self, hex_id: str, solar_score: float):
        """Populated by orbital satellite telemetry mapping arrays."""
        self.master_solar_map[hex_id] = float(solar_score)

    def generate_regional_broadcast(self, macro_zone_prefix: str) -> Dict[str, Any]:
        """Compiles regional updates, filtering out unnecessary coordinates to save bandwidth."""
        filtered_matrix = {}
        for hex_id, solar in self.master_solar_map.items():
            if hex_id.startswith(macro_zone_prefix):
                filtered_matrix[hex_id] = solar
                
        return {
            "SYNC_PROTOCOL": "LUNARPIN_GLOBAL_SOLAR",
            "TARGET_ZONE": macro_zone_prefix,
            "TIMESTAMP_UTC": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "DATA_PRIMITIVES": filtered_matrix
        }
