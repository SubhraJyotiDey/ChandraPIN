"""
ChandraPIN Framework - Delay-Tolerant Networking Serialization Engine
Packages framework coordinates and telemetry directly into CBOR Major Type byte arrays
and appends a trailing CRC-8 checksum for cosmic-ray error detection.
"""
from typing import Tuple
import cbor2
from .weights import AsymmetricTelemetryFrame
from .datums import ALPHABET_LOOKUP

# MED-4: Maximum allowed length for anchor_id strings
_MAX_ANCHOR_ID_LENGTH: int = 16


class DtnSerializer:
    @staticmethod
    def crc8(data: bytes) -> int:
        """
        Calculates standard CRC-8-ATM checksum (polynomial 0x07) over the byte stream.
        """
        crc = 0x00
        for byte in data:
            crc ^= byte
            for _ in range(8):
                if crc & 0x80:
                    crc = (crc << 1) ^ 0x07
                else:
                    crc <<= 1
                crc &= 0xFF
        return crc

    @staticmethod
    def SerializeFrame(
        coordinate_pin: str,
        telemetry: AsymmetricTelemetryFrame,
        current_heading: int,
        tracking_mode: str,
        anchor_id: str = "",
    ) -> bytes:
        """
        Compresses a 12-char coordinate, dynamic weights, and networking states
        into a binary array, and appends a trailing 1-byte CRC-8 checksum.
        Yields exactly 19 bytes (18-byte CBOR payload + 1-byte CRC).
        """
        # 1. Compress 12-character coordinate token to 6 bytes (48 bits total)
        cleaned = coordinate_pin.replace("-", "").upper()
        if len(cleaned) != 12:
            raise ValueError(
                f"Coordinate pin must be exactly 12 characters (excluding hyphens), got {len(cleaned)}"
            )

        # Hardened Input Validation to prevent out-of-bounds KeyError
        indices = []
        for c in cleaned:
            if c not in ALPHABET_LOOKUP:
                raise ValueError(
                    f"Invalid character '{c}' in coordinate pin. Must belong to the ChandraPIN alphabet."
                )
            indices.append(ALPHABET_LOOKUP[c])

        coordinate_bytes = bytearray(6)
        for i in range(6):
            coordinate_bytes[i] = (indices[2 * i] << 4) | indices[2 * i + 1]

        # NEW-3: Validate heading direction
        if current_heading not in range(6):
            raise ValueError(
                f"Invalid heading {current_heading}. Must be in [0, 5]."
            )

        # 2. Extract single environmental bitmask byte
        weight_byte = bytes([telemetry.compile_telemetry_byte(current_heading)])

        # 3. Process tracking state boundaries (Memory-optimized static formatting)
        net_mode = tracking_mode.upper().strip()
        if net_mode == "ABSOLUTE":
            net_payload = "ABS"
        elif net_mode == "LOST":
            net_payload = "LOST"
        else:
            # MED-4: Sanitize and truncate anchor_id to prevent unbounded string growth
            clean_anchor = "".join(char for char in anchor_id.upper() if char.isalnum())
            clean_anchor = clean_anchor[:_MAX_ANCHOR_ID_LENGTH]
            net_payload = f"REL:{clean_anchor}"

        # 4. Construct structural CBOR Major Type array [6-bytes, 1-byte, text]
        packet_list = [bytes(coordinate_bytes), weight_byte, net_payload]
        raw_cbor = cbor2.dumps(packet_list)

        # 5. Append trailing CRC-8 checksum byte
        checksum = DtnSerializer.crc8(raw_cbor)
        return raw_cbor + bytes([checksum])

    @staticmethod
    def VerifyAndDeserializeFrame(packet: bytes) -> Tuple[list, bool]:
        """
        Validates the trailing CRC-8 checksum and returns the parsed payload list
        along with a verification success boolean.
        """
        if len(packet) < 2:
            return [], False

        raw_cbor = packet[:-1]
        received_checksum = packet[-1]
        calculated_checksum = DtnSerializer.crc8(raw_cbor)

        if received_checksum != calculated_checksum:
            return [], False  # Checksum mismatch, data is corrupted

        try:
            payload = cbor2.loads(raw_cbor)
            # Hardened Schema Validation to prevent type confusion or down-stream crashes
            if not isinstance(payload, list) or len(payload) != 3:
                return [], False
            if not isinstance(payload[0], bytes) or len(payload[0]) != 6:
                return [], False
            if not isinstance(payload[1], bytes) or len(payload[1]) != 1:
                return [], False
            if not isinstance(payload[2], str):
                return [], False
            return payload, True
        except Exception:
            return [], False
