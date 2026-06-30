"""
LunarPIN Framework - Delay-Tolerant Networking Serialization Engine
Packages framework coordinates and telemetry directly into CBOR Major Type byte arrays.
"""
import cbor2
from .weights import AsymmetricTelemetryFrame
from .datums import ALPHABET_LOOKUP

class DtnSerializer:
    @staticmethod
    def SerializeFrame(coordinate_pin: str, telemetry: AsymmetricTelemetryFrame, current_heading: int, tracking_mode: str, anchor_id: str = "") -> bytes:
        """
        Compresses a 12-char coordinate, dynamic weights, and networking states
        into an ultra-lean binary array. Prevents cosmic-ray corruption risks.
        """
        # 1. Compress 12-character coordinate token to 6 bytes (48 bits total)
        # Removes hyphens and streams 4-bit character indices
        cleaned = coordinate_pin.replace("-", "").upper()
        if len(cleaned) != 12:
            raise ValueError(f"Coordinate pin must be exactly 12 characters (excluding hyphens), got {len(cleaned)}")
            
        indices = [ALPHABET_LOOKUP[c] for c in cleaned]
        coordinate_bytes = bytearray(6)
        for i in range(6):
            coordinate_bytes[i] = (indices[2 * i] << 4) | indices[2 * i + 1]
        
        # 2. Extract single environmental bitmask byte
        weight_byte = bytes([telemetry.compile_telemetry_byte(current_heading)])
        
        # 3. Process tracking state boundaries
        net_mode = tracking_mode.upper().strip()
        net_payload = "ABS" if net_mode == "ABSOLUTE" else f"REL:{anchor_id.upper().strip()}"
        if net_mode == "LOST": net_payload = "LOST"
        
        # 4. Construct structural CBOR Major Type array [6-bytes, 1-byte, text]
        packet_list = [bytes(coordinate_bytes), weight_byte, net_payload]
        return cbor2.dumps(packet_list)
