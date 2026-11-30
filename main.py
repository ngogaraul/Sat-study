
import struct


def encode_telemetry(satellite_id, temperature, voltage, status):

    # Validate satellite ID
    if not 0 <= satellite_id <= 255:
        raise ValueError("Invalid satellite ID")

    # Validate temperature
    if not -128 <= temperature <= 127:
        raise ValueError("Invalid temperature")

    # Validate voltage
    if not 0 <= voltage <= 65535:
        raise ValueError("Invalid voltage")

    # Validate status
    if not 0 <= status <= 255:
        raise ValueError("Invalid status")

    # Convert values into binary data
    packet = struct.pack(
        '>B2xbHB',
        satellite_id,
        temperature,
        voltage,
        status
    )

    return packet


def decode_telemetry(packet):

    # Check packet length
    if len(packet) != 7:
        raise ValueError("Invalid packet length")

    # Extract telemetry fields
    satellite_id, temperature, voltage, status = struct.unpack(
        '>B2xbHB',
        packet
    )

    return satellite_id, temperature, voltage, status


# Main program
satellite_id = 7
temperature = 25
voltage = 12000
status = 1

# Encode
packet = encode_telemetry(
    satellite_id,
    temperature,
    voltage,
    status
)

print("Encoded packet:", packet.hex())
print("Packet size:", len(packet), "bytes")

# Decode
decoded = decode_telemetry(packet)

print("\nDecoded telemetry:")
print("Satellite ID:", decoded[0])
print("Temperature:", decoded[1])
print("Voltage:", decoded[2])
print("Status:", decoded[3])
