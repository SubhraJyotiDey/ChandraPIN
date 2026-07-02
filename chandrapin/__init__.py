"""
ChandraPIN Framework - Explicit API Exposition
"""
from .datums import (
    MOON_EQUATORIAL_RADIUS_METERS,
    MOON_FLATTENING_FACTOR,
    CHANDRAPIN_ALPHABET,
    ALPHABET_LOOKUP,
    MAX_RECURSION_DEPTH,
    HEX_CELL_SIZE_METERS,
)
from .core_hex import GeodesicHexEngine
from .weights import AsymmetricTelemetryFrame
from .dtn import DtnSerializer
from .central import ChandraCentralRegistry
from .interfaces import DualPresentationEngine

# LOW-3: Programmatically accessible version
__version__ = "1.0.0"

__all__ = [
    "__version__",
    "MOON_EQUATORIAL_RADIUS_METERS",
    "MOON_FLATTENING_FACTOR",
    "CHANDRAPIN_ALPHABET",
    "ALPHABET_LOOKUP",
    "MAX_RECURSION_DEPTH",
    "HEX_CELL_SIZE_METERS",
    "GeodesicHexEngine",
    "AsymmetricTelemetryFrame",
    "DtnSerializer",
    "ChandraCentralRegistry",
    "DualPresentationEngine",
]
