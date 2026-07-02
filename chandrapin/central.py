"""
ChandraPIN Framework - Central Control State Registry
Maintains the master global graph and packages regional sync broadcasts.
"""
import bisect
import datetime
import logging
from typing import Dict, Any, List, Tuple

logger = logging.getLogger(__name__)


class ChandraCentralRegistry:
    def __init__(self):
        # Global Master Registry Mapping: { hex_id: float }
        self.master_solar_map: Dict[str, float] = {}
        # HIGH-4: Sorted key index for O(log n) prefix lookups
        self._sorted_keys: List[str] = []

    def seed_permanent_solar_reach(self, hex_id: str, solar_score: float):
        """Populated by orbital satellite telemetry mapping arrays."""
        # NEW-4: Validate solar score bounds
        if not (0.0 <= solar_score <= 1.0):
            raise ValueError(
                f"Solar score {solar_score} out of valid range [0.0, 1.0]"
            )
        # LOW-4: Idempotency guard — log warning on overwrite
        if hex_id in self.master_solar_map:
            old_value = self.master_solar_map[hex_id]
            if old_value != float(solar_score):
                logger.warning(
                    "Overwriting solar score for %s: %.4f -> %.4f",
                    hex_id, old_value, float(solar_score),
                )
        self.master_solar_map[hex_id] = float(solar_score)

        # HIGH-4: Maintain sorted index via bisect insertion
        insert_pos = bisect.bisect_left(self._sorted_keys, hex_id)
        if insert_pos >= len(self._sorted_keys) or self._sorted_keys[insert_pos] != hex_id:
            self._sorted_keys.insert(insert_pos, hex_id)

    def generate_regional_broadcast(self, macro_zone_prefix: str) -> Dict[str, Any]:
        """Compiles regional updates using O(log n) prefix bisection instead of linear scan."""
        # HIGH-4: Use bisect to find the start/end range of matching keys
        start = bisect.bisect_left(self._sorted_keys, macro_zone_prefix)
        filtered_matrix: Dict[str, float] = {}

        for i in range(start, len(self._sorted_keys)):
            key = self._sorted_keys[i]
            if key.startswith(macro_zone_prefix):
                filtered_matrix[key] = self.master_solar_map[key]
            else:
                break  # Sorted order guarantees no more matches after this

        # Bandwidth-optimized integer Unix Epoch Timestamp (relative UTC seconds since 1970)
        timestamp_epoch = int(datetime.datetime.now(datetime.timezone.utc).timestamp())

        return {
            "SYNC_PROTOCOL": "CHANDRAPIN_GLOBAL_SOLAR",
            "TARGET_ZONE": macro_zone_prefix,
            "TIMESTAMP_EPOCH": timestamp_epoch,
            "DATA_PRIMITIVES": filtered_matrix,
        }
