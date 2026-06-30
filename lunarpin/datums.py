"""
LunarPIN Framework - Celestial Body Geodetic Datums
References: IAU/IAG Working Group on Cartographic Coordinates
"""
from typing import Final, Dict

# IAU Moon-2000 Ellipsoid Constants
MOON_EQUATORIAL_RADIUS_METERS: Final[float] = 1737400.0
MOON_FLATTENING_FACTOR: Final[float] = 0.0

# 16 Phonetically-Distinct Characters (Prevents acoustic confusion over VHF radio)
LUNARPIN_ALPHABET: Final[str] = "23456789CJKLMPFT"
ALPHABET_LOOKUP: Final[Dict[str, int]] = {char: idx for idx, char in enumerate(LUNARPIN_ALPHABET)}

# Hierarchical Hexagonal Decomposition Scale
APERTURE_FACTOR: Final[int] = 4
MAX_RECURSION_DEPTH: Final[int] = 12  # Level 12 yields the tactical ~0.92m micro-cell
