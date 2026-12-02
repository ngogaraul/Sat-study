
"""CRC-16-CCITT checksum implementation."""


def crc16_ccitt(data: bytes, init_val: int = 0xFFFF) -> int:
    """Return the CRC-16-CCITT checksum for a byte sequence."""
    # Start the checksum with the caller's initial 16-bit CRC state.
    crc = init_val
    # Process the data one byte at a time.
    for byte in data:
        # Mix the byte into the most significant portion of the CRC.take byte and shift it into the CRC's high byte.
        crc ^= byte << 8
        # Process all eight bits of the current byte.
        for _ in range(8):
            # Test whether the CRC's most significant bit is set.
            if crc & 0x8000:
                # Shift left and apply the CRC-16-CCITT polynomial 0x1021.
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                # Shift left without applying the polynomial.
                crc = (crc << 1) & 0xFFFF
    # Return the final 16-bit CRC value.
    return crc
