"""
ChandraPIN Framework - Geodesic Hierarchical Hexagonal Tiling Engine
Uses 2D axial coordinates on the Polar Stereographic plane with bisection parent tracking.
Implements forward projection, reverse decoding, and 6-neighbor adjacency solvers.
"""
import math
from typing import Tuple, List
from .datums import (
    MOON_EQUATORIAL_RADIUS_METERS,
    CHANDRAPIN_ALPHABET,
    ALPHABET_LOOKUP,
    MAX_RECURSION_DEPTH,
    HEX_CELL_SIZE_METERS,
    LATITUDE_MIN,
    LATITUDE_MAX,
    LONGITUDE_MIN,
    LONGITUDE_MAX,
)


class GeodesicHexEngine:
    @staticmethod
    def ForwardProjection(latitude: float, longitude: float, depth: int = MAX_RECURSION_DEPTH) -> str:
        """
        Converts Selenographic Coordinates to a 12-character base-9 hexagonal string.
        Yields sub-meter (~0.92m) tactical precision using Polar Stereographic axial hex grids.

        Args:
            latitude:  Selenographic latitude  in degrees [-90, +90].
            longitude: Selenographic longitude in degrees [-180, +180].
            depth:     Recursion depth (default 12).

        Raises:
            ValueError: If latitude or longitude is out of valid range.
        """
        # CRIT-1: Strict bounds validation
        if not (LATITUDE_MIN <= latitude <= LATITUDE_MAX):
            raise ValueError(
                f"Latitude {latitude} out of valid range [{LATITUDE_MIN}, {LATITUDE_MAX}]"
            )
        if not (LONGITUDE_MIN <= longitude <= LONGITUDE_MAX):
            raise ValueError(
                f"Longitude {longitude} out of valid range [{LONGITUDE_MIN}, {LONGITUDE_MAX}]"
            )
        # NEW-1: Validate recursion depth
        if not (1 <= depth <= MAX_RECURSION_DEPTH):
            raise ValueError(
                f"Depth {depth} out of valid range [1, {MAX_RECURSION_DEPTH}]"
            )

        lat_val = min(89.99999, latitude)
        lat_rad = math.radians(lat_val)
        lon_rad = math.radians((longitude + 180) % 360 - 180)

        # 1. Project onto South Polar Stereographic Plane (covers the entire Moon)
        r_p = 2.0 * MOON_EQUATORIAL_RADIUS_METERS * math.tan(math.pi / 4.0 + lat_rad / 2.0)
        x = r_p * math.sin(lon_rad)
        y = -r_p * math.cos(lon_rad)

        # 2. Convert to axial hex coordinates at highest resolution
        # CRIT-3: Uses derived constant instead of magic number
        q = (math.sqrt(3.0) / 3.0 * x - 1.0 / 3.0 * y) / HEX_CELL_SIZE_METERS
        r = (2.0 / 3.0 * y) / HEX_CELL_SIZE_METERS

        q_target = round(q)
        r_target = round(r)

        # 3. Track parents upwards to Level 0
        q_levels = [0] * (depth + 1)
        r_levels = [0] * (depth + 1)
        q_levels[depth] = q_target
        r_levels[depth] = r_target

        for level in range(depth, 0, -1):
            q_levels[level - 1] = round(q_levels[level] / 2.0)
            r_levels[level - 1] = round(r_levels[level] / 2.0)

        # 4. Extract relative child offsets and build token string
        compiled_tokens = []
        for level in range(1, depth + 1):
            dq = q_levels[level] - 2 * q_levels[level - 1]
            dr = r_levels[level] - 2 * r_levels[level - 1]

            # Map dq, dr (both in [-1, 1]) to index in range [0, 8]
            # CRIT-2: Now uses exactly 9 characters matching the 9 possible offsets
            char_selector = (dq + 1) * 3 + (dr + 1)
            compiled_tokens.append(CHANDRAPIN_ALPHABET[char_selector])

        raw_str = "".join(compiled_tokens)
        return f"{raw_str[0:3]}-{raw_str[3:6]}-{raw_str[6:9]}-{raw_str[9:12]}"

    @staticmethod
    def ReverseProjection(geocode: str, lat_ref: float = -86.9, lon_ref: float = 70.0) -> Tuple[float, float]:
        """
        Translates a 12-character ChandraPIN geocode back to central latitude/longitude,
        using an approximate reference center to resolve the local bisection sector.

        Args:
            geocode: Formatted ChandraPIN string (XXX-XXX-XXX-XXX).
            lat_ref: Reference latitude for sector resolution.
            lon_ref: Reference longitude for sector resolution.

        Returns:
            Tuple of (latitude, longitude) in degrees.

        Raises:
            ValueError: If geocode length or characters are invalid.
        """
        cleaned = geocode.replace("-", "").upper()
        if len(cleaned) != 12:
            raise ValueError(
                f"ChandraPIN geocode must be exactly 12 characters (excluding hyphens), got {len(cleaned)}"
            )

        # Validate reference coordinates bounds
        if not (LATITUDE_MIN <= lat_ref <= LATITUDE_MAX) or not (LONGITUDE_MIN <= lon_ref <= LONGITUDE_MAX):
            raise ValueError("Reference coordinates are out of valid range.")

        # 1. Calculate projected Cartesian reference point
        lat_ref_rad = math.radians(lat_ref)
        lon_ref_rad = math.radians((lon_ref + 180) % 360 - 180)
        r_p_ref = 2.0 * MOON_EQUATORIAL_RADIUS_METERS * math.tan(math.pi / 4.0 + lat_ref_rad / 2.0)
        x_ref = r_p_ref * math.sin(lon_ref_rad)
        y_ref = -r_p_ref * math.cos(lon_ref_rad)

        # 2. Get axial hex reference coordinates at Level 12
        q_ref = round((math.sqrt(3.0) / 3.0 * x_ref - 1.0 / 3.0 * y_ref) / HEX_CELL_SIZE_METERS)
        r_ref = round((2.0 / 3.0 * y_ref) / HEX_CELL_SIZE_METERS)

        # 3. Decode offset levels 1 to 12
        q_offset = 0
        r_offset = 0
        for c in cleaned:
            if c not in ALPHABET_LOOKUP:
                raise ValueError(f"Invalid character '{c}' in ChandraPIN geocode.")
            idx = ALPHABET_LOOKUP[c]
            # LOGIC-2: Reject reserved alphabet characters (indices 9 to 15)
            if idx >= 9:
                raise ValueError(
                    f"Character '{c}' is reserved and not allowed in geocodes."
                )
            dq = (idx // 3) - 1
            dr = (idx % 3) - 1
            q_offset = q_offset * 2 + dq
            r_offset = r_offset * 2 + dr

        # 4. Resolve the root sector q0, r0 relative to reference
        q0 = round((q_ref - q_offset) / 4096.0)
        r0 = round((r_ref - r_offset) / 4096.0)

        q_target = q0 * 4096 + q_offset
        r_target = r0 * 4096 + r_offset

        # 5. Convert Level 12 axial hex coordinates back to projected Cartesian x, y
        x = HEX_CELL_SIZE_METERS * math.sqrt(3.0) * (q_target + r_target / 2.0)
        y = HEX_CELL_SIZE_METERS * 1.5 * r_target

        # 6. Convert projected Cartesian x, y back to latitude and longitude
        r_p = math.sqrt(x**2 + y**2)
        if r_p == 0.0:
            return -90.0, 0.0  # Exact South Pole center

        lon_rad = math.atan2(x, -y)
        lat_rad = 2.0 * math.atan(r_p / (2.0 * MOON_EQUATORIAL_RADIUS_METERS)) - math.pi / 2.0

        lat = math.degrees(lat_rad)
        lon = math.degrees(lon_rad)
        lon = (lon + 180) % 360 - 180  # Normalize to [-180, 180]
        
        # Output bounds validation to prevent out-of-range outputs from corrupted inputs
        if not (-90.0 <= lat <= 90.0) or not (-180.0 <= lon <= 180.0) or math.isnan(lat) or math.isnan(lon):
            raise ValueError("Decoded coordinates are out of valid selenographic range.")

        return lat, lon

    @staticmethod
    def GetDistance(geocode_a: str, geocode_b: str, lat_ref: float = -86.9, lon_ref: float = 70.0) -> float:
        """
        Calculates the great-circle distance in meters between two ChandraPIN geocodes
        using the Haversine formula on their decoded coordinates.
        """
        lat_a, lon_a = GeodesicHexEngine.ReverseProjection(geocode_a, lat_ref, lon_ref)
        lat_b, lon_b = GeodesicHexEngine.ReverseProjection(geocode_b, lat_ref, lon_ref)
        
        # Haversine formula
        phi_a = math.radians(lat_a)
        phi_b = math.radians(lat_b)
        delta_phi = math.radians(lat_b - lat_a)
        delta_lambda = math.radians(lon_b - lon_a)
        
        a = math.sin(delta_phi / 2.0)**2 + math.cos(phi_a) * math.cos(phi_b) * math.sin(delta_lambda / 2.0)**2
        c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
        
        return MOON_EQUATORIAL_RADIUS_METERS * c

    @staticmethod
    def GetNeighbors(geocode: str, lat_ref: float = -86.9, lon_ref: float = 70.0) -> List[str]:
        """
        Computes the ChandraPIN geocodes of the 6 surrounding pointy-topped hexagons
        directly in the axial index domain, using a reference center for decoding.

        Args:
            geocode: Formatted ChandraPIN string (XXX-XXX-XXX-XXX).
            lat_ref: Reference latitude for sector resolution.
            lon_ref: Reference longitude for sector resolution.

        Returns:
            List of 6 neighbor geocode strings.
        """
        # 1. Decode center geocode to get its absolute q_target, r_target
        lat_center, lon_center = GeodesicHexEngine.ReverseProjection(geocode, lat_ref, lon_ref)

        # Recalculate its q_target, r_target
        lat_val = min(89.99999, lat_center)
        lat_rad = math.radians(lat_val)
        lon_rad = math.radians((lon_center + 180) % 360 - 180)
        r_p = 2.0 * MOON_EQUATORIAL_RADIUS_METERS * math.tan(math.pi / 4.0 + lat_rad / 2.0)
        x = r_p * math.sin(lon_rad)
        y = -r_p * math.cos(lon_rad)

        q_center = round((math.sqrt(3.0) / 3.0 * x - 1.0 / 3.0 * y) / HEX_CELL_SIZE_METERS)
        r_center = round((2.0 / 3.0 * y) / HEX_CELL_SIZE_METERS)

        # 2. Clockwise directions: E, SE, SW, W, NW, NE
        directions = [(1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1)]
        neighbor_geocodes = []

        for dq_dir, dr_dir in directions:
            qn = q_center + dq_dir
            rn = r_center + dr_dir

            # Reconstruct parent levels for this neighbor
            q_levels = [0] * 13
            r_levels = [0] * 13
            q_levels[12] = qn
            r_levels[12] = rn

            for level in range(12, 0, -1):
                q_levels[level - 1] = round(q_levels[level] / 2.0)
                r_levels[level - 1] = round(r_levels[level] / 2.0)

            compiled_tokens = []
            for level in range(1, 13):
                dq_child = q_levels[level] - 2 * q_levels[level - 1]
                dr_child = r_levels[level] - 2 * r_levels[level - 1]
                char_selector = (dq_child + 1) * 3 + (dr_child + 1)
                compiled_tokens.append(CHANDRAPIN_ALPHABET[char_selector])

            raw_str = "".join(compiled_tokens)
            neighbor_geocodes.append(f"{raw_str[0:3]}-{raw_str[3:6]}-{raw_str[6:9]}-{raw_str[9:12]}")

        return neighbor_geocodes
