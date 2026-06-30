# LunarPIN Framework: Geodesic Hierarchical Spatial Addressing & Routing

The **LunarPIN Framework** is an institutional-grade, modular Python package defining a hierarchical geodesic addressing schema on the lunar surface. It integrates spatial indexing with kinematic traversability telemetry, space-grade CBOR/DTN serialization, and central command state sync networks.

---

## 1. Package Architecture

The framework is structured as follows:

```text
lunarpin_analyzer/
├── pyproject.toml             # PEP 517 build configuration
├── LICENSE                    # MIT license
├── README.md                  # Technical specification & documentation
├── lunarpin/                  # Production Library
│   ├── __init__.py            # API Exposition
│   ├── datums.py              # Geodetic constants (IAU Moon-2000)
│   ├── core_hex.py            # Level-12 Recursive Aperture-4 Geodesic Tiling Engine
│   ├── weights.py             # Asymmetric directional friction weight frames
│   ├── dtn.py                 # Space-optimized 18-byte CBOR/DTN serializer
│   ├── central.py             # Central Command registry & state broadcast engine
│   └── interfaces.py          # Asymmetric machine telemetry vs. astronaut HUD presenters
└── tests/
    └── test_flight_bounds.py  # Automated flight-safety assertions
```

---

## 2. Technical Specifications

### 2.1 Geodetic Datum & Hexagonal Engine
*   **Coordinate Reference System:** IAU/IAG Moon-2000 ellipsoid model ($R = 1,737,400\text{ meters}$, flattening $f = 0.0$, perfect sphere).
*   **Alphabet:** 16 phonetically distinct characters (`23456789CJKLMPFT`) selected to eliminate VHF/voice communication errors under high-radiation solar environments.
*   **Hierarchical Resolution:** Operates on an Aperture-4 recursive grid subdivision down to **Level 12** ($\approx 0.92\text{m}$ micro-cell tactical precision).
*   **Forward Geocoding Output:** Standardized formatted string: `XXX-XXX-XXX-XXX`.

### 2.2 Asymmetric Kinematic Weights
Unlike standard 2D static coordinates, LunarPIN tiles carry directional traversability indices:
*   **Permanent Solar Constancy Layer:** Solar reach probability score $[0.0, 1.0]$ sourced from satellite telemetry.
*   **Dynamic Traversability Layer:** Heading-dependent path weights representing friction, terrain slope, or obstacles (6 directions matching hexagonal cell edges).
*   **Telemetry Byte Compression:** Compresses permanent solar reach and active heading traversability into a single compact 8-bit telemetry byte:
    *   **Bits [7:4]** $\rightarrow$ Variable Traversability Cost (0–15 scale)
    *   **Bits [3:0]** $\rightarrow$ Permanent Solar Reach Score (0–15 scale)

### 2.3 Delay-Tolerant Networking (DTN) Serialization
Framer coordinates and environmental states are compressed into a compact **18-byte CBOR Major Type array** layout:
*   **6-byte binary payload** encoding the 12-char coordinate string (4 bits per character).
*   **1-byte telemetry bitmask** specifying solar reach and directional terrain friction.
*   **Variable/Text state payload** indicating relative positioning anchors or lost-tracking modes.

---

## 3. Installation

Install the package in editable mode with dependencies:
```bash
pip install -e .
```

---

## 4. Quick Start Usage

### Geodesic Hex Encoding
```python
from lunarpin.core_hex import GeodesicHexEngine

# Forward project coordinates to a Level-12 LunarPIN token
hex_token = GeodesicHexEngine.ForwardProjection(-89.9, 45.0)
print(hex_token) # e.g. "TFC-M27-P3K-L4J"
```

### Telemetry Weight Update & DTN Serialization
```python
from lunarpin.weights import AsymmetricTelemetryFrame
from lunarpin.dtn import DtnSerializer

# Instantiate weight frame (solar score 0.8)
frame = AsymmetricTelemetryFrame("TFC-M27-P3K-L4J", permanent_solar_score=0.8)

# Update heading difficulty (ingress direction 0 has a slope multiplier of 4.0)
frame.update_heading_cost(ingress_direction=0, friction_multiplier=4.0)

# Pack frame into an 18-byte DTN packet
packet = DtnSerializer.SerializeFrame(
    "TFC-M27-P3K-L4J", frame, current_heading=0, tracking_mode="RELATIVE", anchor_id="LANDER1"
)
print(packet.hex())
```

---

## 5. Testing & Verification

Run the automated flight-safety test suite:
```bash
python -m unittest tests/test_flight_bounds.py
```
