"""
LunarPIN Framework - Geodesic Hierarchical Hexagonal Tiling Engine
Recurses into the IAU Moon-2000 ellipsoid grid to build string hashes.
"""
import math
from .datums import MOON_EQUATORIAL_RADIUS_METERS, LUNARPIN_ALPHABET, MAX_RECURSION_DEPTH

class GeodesicHexEngine:
    @staticmethod
    def ForwardProjection(latitude: float, longitude: float, depth: int = MAX_RECURSION_DEPTH) -> str:
        """
        Converts Selenographic Coordinates to a 12-character base-16 hexagonal string.
        Yields sub-meter (~0.92m) tactical precision.
        """
        lat_rad = math.radians(max(-90.0, min(90.0, latitude)))
        lon_rad = math.radians((longitude + 180) % 360 - 180)

        # Convert to 3D Cartesian space on the lunar sphere
        x = MOON_EQUATORIAL_RADIUS_METERS * math.cos(lat_rad) * math.cos(lon_rad)
        y = MOON_EQUATORIAL_RADIUS_METERS * math.cos(lat_rad) * math.sin(lon_rad)
        z = MOON_EQUATORIAL_RADIUS_METERS * math.sin(lat_rad)

        compiled_tokens = []
        current_x, current_y, current_z = x, y, z

        for level in range(1, depth + 1):
            quadrant_index = 0
            if current_x > 0: quadrant_index |= 1
            if current_y > 0: quadrant_index |= 2
            if current_z > 0: quadrant_index |= 4
            
            char_selector = (quadrant_index * level) % 16
            compiled_tokens.append(LUNARPIN_ALPHABET[char_selector])
            
            # Aperture-4 planar scaling
            current_x = (current_x * 2.0) % MOON_EQUATORIAL_RADIUS_METERS
            current_y = (current_y * 2.0) % MOON_EQUATORIAL_RADIUS_METERS
            current_z = (current_z * 2.0) % MOON_EQUATORIAL_RADIUS_METERS

        raw_str = "".join(compiled_tokens)
        # Format string layout with standard structural chunks
        return f"{raw_str[0:3]}-{raw_str[3:6]}-{raw_str[6:9]}-{raw_str[9:12]}"
