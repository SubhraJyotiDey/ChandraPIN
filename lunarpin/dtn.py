from .encoding import ALPHABET, clean_pin, format_pin

def encode_dtn(pin_code: str) -> bytes:
    """
    Compresses a LunarPIN (10 characters) into a compact raw binary payload
    and wraps it as a CBOR byte string (major type 2) per RFC 8949.
    
    :param pin_code: The LunarPIN code string (formatted or unformatted)
    :return: CBOR-serialized byte string
    """
    cleaned = clean_pin(pin_code)
    
    # Map characters to their 4-bit indices in the alphabet
    indices = [ALPHABET.index(c) for c in cleaned]
    
    # 10 characters = 40 bits = 5 bytes
    payload = bytearray(5)
    for i in range(5):
        payload[i] = (indices[2 * i] << 4) | indices[2 * i + 1]
    
    # CBOR byte string header for length 5 is 0x45
    cbor_header = bytes([0x45])
    return cbor_header + bytes(payload)

def decode_dtn(cbor_data: bytes) -> str:
    """
    Deserializes a CBOR byte string (major type 2) back to a formatted LunarPIN.
    
    :param cbor_data: The CBOR byte string representation of the LunarPIN
    :return: Formatted LunarPIN string
    """
    if not cbor_data:
        raise ValueError("CBOR data is empty")
        
    header = cbor_data[0]
    payload = cbor_data[1:]
    
    if header == 0x45:
        # 5 bytes payload = 10 characters
        if len(payload) != 5:
            raise ValueError(f"Invalid payload length for 10-char LunarPIN: expected 5 bytes, got {len(payload)}")
        
        indices = []
        for b in payload:
            indices.append(b >> 4)
            indices.append(b & 0x0F)
    else:
        raise ValueError(f"Unsupported CBOR header 0x{header:02X}. Expected 0x45 (5-byte) byte string.")
        
    # Rebuild PIN from indices
    try:
        raw_pin = "".join([ALPHABET[idx] for idx in indices])
    except IndexError as e:
        raise ValueError("CBOR payload contains byte values outside the valid alphabet range.") from e
        
    return format_pin(raw_pin)
