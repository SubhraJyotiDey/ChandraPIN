import re
import math

# LunarPIN 16-character alphabet
ALPHABET = ['2', '3', '4', '5', '6', '7', '8', '9', 'C', 'J', 'K', 'L', 'M', 'P', 'F', 'T']
ALPHABET_SET = set(ALPHABET)

# 4x4 coordinate division grid (Row 0 is North, Col 0 is West)
GRID = [
    ['F', 'C', '9', '8'],
    ['J', '3', '2', '7'],
    ['K', '4', '5', '6'],
    ['L', 'M', 'P', 'T']
]

# Quick mapping from character to (row, col) index
CHAR_TO_INDEX = {
    'F': (0, 0), 'C': (0, 1), '9': (0, 2), '8': (0, 3),
    'J': (1, 0), '3': (1, 1), '2': (1, 2), '7': (1, 3),
    'K': (2, 0), '4': (2, 1), '5': (2, 2), '6': (2, 3),
    'L': (3, 0), 'M': (3, 1), 'P': (3, 2), 'T': (3, 3)
}

# Regex to validate LunarPIN formatting strictly (only 16-character alphabet)
STRICT_PIN_REGEX = re.compile(r'^[2-9CJKLMPT F]{3}-[2-9CJKLMPT F]{3}-[2-9CJKLMPT F]{4}$', re.IGNORECASE)

# Schema-based regex as specified in documentation (allows C-L and P-T ranges)
SCHEMA_PIN_REGEX = re.compile(r'^[2-9C-LP-T]{3}-[2-9C-LP-T]{3}-[2-9C-LP-T]{4}$', re.IGNORECASE)

def clean_pin(pin_code: str) -> str:
    """
    Cleans a formatted or unformatted PIN string, converting to uppercase,
    removing hyphens, and validating that characters are in the alphabet.
    """
    cleaned = pin_code.replace('-', '').upper()
    if len(cleaned) != 10:
        raise ValueError(f"Invalid LunarPIN length: {len(cleaned)} characters. Must be exactly 10 characters (ignoring hyphens).")
    
    for c in cleaned:
        if c not in ALPHABET_SET:
            raise ValueError(f"Invalid character '{c}' in LunarPIN. Allowed characters are: {' '.join(ALPHABET)}")
    
    return cleaned

def format_pin(raw_pin: str) -> str:
    """
    Formats a raw 10-character LunarPIN into the standard formatted string:
    'XXX-XXX-XXXX'.
    """
    if len(raw_pin) == 10:
        return f"{raw_pin[0:3]}-{raw_pin[3:6]}-{raw_pin[6:10]}"
    else:
        raise ValueError(f"Cannot format PIN with length {len(raw_pin)}. Must be exactly 10 characters.")

def validate_pin(pin_code: str, strict: bool = True) -> bool:
    """
    Validates if a LunarPIN is structurally valid.
    
    :param pin_code: The PIN code string (formatted or unformatted)
    :param strict: If True, uses the strict 16-character alphabet regex.
                   If False, uses the schema-compatible regex.
    :return: True if valid, False otherwise
    """
    # If unformatted, format it first to test against regex
    cleaned = pin_code.replace('-', '').upper()
    if len(cleaned) != 10:
        return False
    
    formatted = format_pin(cleaned)
    regex = STRICT_PIN_REGEX if strict else SCHEMA_PIN_REGEX
    return bool(regex.match(formatted))

def encode_coordinates(latitude: float, longitude: float) -> str:
    """
    Encodes Selenographic coordinates (latitude, longitude) into a LunarPIN.
    
    :param latitude: Latitude in degrees [-90.0, 90.0]
    :param longitude: Longitude in degrees [-180.0, 180.0]
    :return: Formatted LunarPIN address (10 characters)
    """
    # Clamp inputs to bounds
    lat = max(-90.0, min(90.0, latitude))
    lon = max(-180.0, min(180.0, longitude))
    
    # Initialize bounds for Level 0
    lat_min, lat_max = -90.0, 90.0
    lon_min, lon_max = -180.0, 180.0
    
    raw_pin = []
    
    for level in range(10):
        # Calculate grid cell widths at current level
        d_lat = (lat_max - lat_min) / 4.0
        d_lon = (lon_max - lon_min) / 4.0
        
        # Calculate Row index (Row 0 is North/top, Row 3 is South/bottom)
        # Using fraction relative to lat_min
        if lat_max == lat_min:
            row = 0
        else:
            row_fraction = (lat - lat_min) / d_lat
            row = 3 - int(math.floor(row_fraction))
            row = max(0, min(3, row))
            
        # Calculate Col index (Col 0 is West/left, Col 3 is East/right)
        if lon_max == lon_min:
            col = 0
        else:
            col_fraction = (lon - lon_min) / d_lon
            col = int(math.floor(col_fraction))
            col = max(0, min(3, col))
            
        # Append corresponding character
        raw_pin.append(GRID[row][col])
        
        # Update bounds to the selected grid cell
        lat_min = lat_min + (3 - row) * d_lat
        lat_max = lat_min + d_lat
        lon_min = lon_min + col * d_lon
        lon_max = lon_min + d_lon
        
    pin_str = "".join(raw_pin)
    return format_pin(pin_str)

def decode_pin(pin_code: str) -> dict:
    """
    Decodes a LunarPIN (formatted or unformatted) into Selenographic coordinates.
    
    :param pin_code: The LunarPIN code string (10 characters)
    :return: Dict containing latitude and longitude
    """
    cleaned = clean_pin(pin_code)
    
    # Decode planar portion (first 10 characters)
    lat_min, lat_max = -90.0, 90.0
    lon_min, lon_max = -180.0, 180.0
    
    for level in range(10):
        c = cleaned[level]
        row, col = CHAR_TO_INDEX[c]
        
        d_lat = (lat_max - lat_min) / 4.0
        d_lon = (lon_max - lon_min) / 4.0
        
        # Update bounds to selected grid cell
        lat_min = lat_min + (3 - row) * d_lat
        lat_max = lat_min + d_lat
        lon_min = lon_min + col * d_lon
        lon_max = lon_min + d_lon
        
    # Final coordinates are the center of the resolved 2D grid cell
    lat_center = (lat_min + lat_max) / 2.0
    lon_center = (lon_min + lon_max) / 2.0
    
    result = {
        'latitude': round(lat_center, 6),
        'longitude': round(lon_center, 6)
    }
    return result
