"""
ChandraPIN Framework - Celestial Body Geodetic Datums
References: IAU/IAG Working Group on Cartographic Coordinates
"""
import math
from typing import Final, Dict

# IAU Moon-2000 Ellipsoid Constants
MOON_EQUATORIAL_RADIUS_METERS: Final[float] = 1737400.0
MOON_FLATTENING_FACTOR: Final[float] = 0.0

# 16 Phonetically-Distinct Characters (Prevents acoustic confusion over VHF radio)
# Selected to exclude vowels (A,E,I,O,U), visually ambiguous glyphs (0,1,B,Z),
# and acoustically confusable pairs over VHF radio channels.
CHANDRAPIN_ALPHABET: Final[str] = "2C3J4K5L6M7P8F9T"
ALPHABET_LOOKUP: Final[Dict[str, int]] = {char: idx for idx, char in enumerate(CHANDRAPIN_ALPHABET)}

# Hierarchical Hexagonal Decomposition Scale
MAX_RECURSION_DEPTH: Final[int] = 12  # Level 12 yields the tactical ~0.92m micro-cell

# Level-12 Hex Cell Size (meters)
# The South Polar Stereographic projection maps the lunar surface onto a 2D plane.
# The hex cell flat-to-flat width at Level 12 is 0.92 meters, achieving sub-meter
# tactical precision while maintaining integer axial coordinates.
HEX_CELL_SIZE_METERS: Final[float] = 0.92

# Valid coordinate ranges
LATITUDE_MIN: Final[float] = -90.0
LATITUDE_MAX: Final[float] = 90.0
LONGITUDE_MIN: Final[float] = -180.0
LONGITUDE_MAX: Final[float] = 180.0
