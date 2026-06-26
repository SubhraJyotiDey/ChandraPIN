# LunarPIN Spatial Addressing and Heatmap Analysis Tool

This project implements the **LunarPIN Digital Spatial Addressing Protocol** in Python and provides a **Heatmap Analysis Tool** to extract lunar water ice and surface scattering locations from $m-\chi$ polarimetric decomposition remote sensing images (PNG/PDF).

## Table of Contents
1. [Protocol Specifications](#1-protocol-specifications)
2. [Project Structure](#2-project-structure)
3. [Installation](#3-installation)
4. [API Usage](#4-api-usage)
5. [CLI Tool Usage](#5-cli-tool-usage)
6. [Testing](#6-testing)

---

## 1. Protocol Specifications

- **Reference Ellipsoid**: IAU/IAG Moon-2000 Datum ($R = 1,737,400$ meters, $f = 0.0$).
- **Alphabet**: `23456789CJKLMPFT` (16 phonetic-distinct characters).
- **Coordinate Grid Division**:
  ```
  Row 0: F, C, 9, 8
  Row 1: J, 3, 2, 7
  Row 2: K, 4, 5, 6
  Row 3: L, M, P, T
  ```
- **Planar Grid Resolution**: Level 10 recursive division provides a cell of exactly $\approx 5.20\text{ m} \times 5.20\text{ m}$.
- **DTN CBOR Packaging**: Compressed as a 4-bit-per-character binary stream wrapped in standard CBOR major type 2 byte-string.
  - 10-char LunarPIN -> 5 bytes payload (CBOR header `0x45`).

---

## 2. Project Structure

```
lunarpin_analyzer/
├── lunarpin/
│   ├── __init__.py          # Package entry point
│   ├── coordinates.py       # Geodetic calculations & projections
│   ├── encoding.py          # LunarPIN encoder/decoder
│   ├── dtn.py               # Delay-Tolerant Networking serializer
│   └── analyzer.py          # Heatmap color segmentation & clustering
├── tests/
│   └── test_lunarpin.py     # Unit test suite
├── main.py                  # CLI entry point
├── requirements.txt         # Package dependencies
└── README.md                # Documentation (this file)
```

---

## 3. Installation

1. Install Python 3.8 or higher.
2. Install the dependencies:
   ```bash
   pip install -r requirements.txt
   ```
   *Note: `pymupdf` is required only if processing PDF files.*

---

## 4. API Usage

### Geodetic Coordinate Transformations
```python
from lunarpin import selenographic_to_cartesian, cartesian_to_selenographic

# Selenographic to Cartesian (ECEF equivalent)
cart = selenographic_to_cartesian(-80.5, 45.2, -150.0)
print(cart)  # {'x': ..., 'y': ..., 'z': ...}

# Cartesian to Selenographic
coord = cartesian_to_selenographic(cart['x'], cart['y'], cart['z'])
print(coord)  # {'latitude': -80.5, 'longitude': 45.2, 'altitude': -150.0}
```

### LunarPIN Encoding and Decoding
```python
from lunarpin import encode_coordinates, decode_pin

# Encode coordinate
pin = encode_coordinates(-89.9, 0.0)
print(pin)  # e.g., 'LMT-PPP-MMMM'

# Decode PIN
coords = decode_pin("LMT-PPP-MMMM")
print(coords)  # {'latitude': ..., 'longitude': ...}
```

### Delay-Tolerant Networking (DTN) CBOR Serialization
```python
from lunarpin import encode_dtn, decode_dtn

# Compress LunarPIN into CBOR byte string
cbor_data = encode_dtn("LPJ-K8T-P4C3")
print(cbor_data.hex())  # '45bd9a6fd281'

# Decompress back to LunarPIN
pin = decode_dtn(cbor_data)
print(pin)  # 'LPJ-K8T-P4C3'
```

---

## 5. CLI Tool Usage

The CLI script (`main.py`) processes polarimetric remote sensing heatmaps and isolates regions based on scattering dominance.

### Run with Equirectangular Bounding Box
For heatmaps mapped in Equirectangular (Plate Carrée) projection, specify the latitude and longitude bounds:
```bash
python main.py /path/to/heatmap.png --projection equirectangular --bounds -90 90 -180 180
```

### Run with Polar Stereographic (South/North Pole)
For polar heatmaps, specify the pole, outer limit latitude, and central meridian longitude:
```bash
python main.py /path/to/polar_heatmap.pdf --projection polar --pole South --lat-limit -80 --lon-meridian 0 --out-dir ./output
```

### Output Files Generated
1. **`lunar_ice_locations.csv`**: Contains pinpointed cluster centroids of water ice (Volume Scattering / Green dominant).
2. **`lunar_ice_locations_raw.csv`**: Contains individual downsampled pixels belonging to green regions.
3. **`lunar_surface_locations.csv`**: Contains pinpointed cluster centroids of surface scattering (Blue dominant).
4. **`lunar_surface_locations_raw.csv`**: Contains individual downsampled pixels belonging to blue regions.

---

## 6. Testing

Run the automated test suite to verify code correctness:
```bash
python -m unittest tests/test_lunarpin.py
```
