
# Spacecraft Telemetry Packet Tool

## About

This project demonstrates how spacecraft telemetry data can be encoded into binary packets and decoded back into readable values using Python.

## Technologies

- Python
- Python struct module
- Git
- GitHub

## Current Features

- Telemetry encoding
- Telemetry decoding
- Temperature validation
- Voltage validation
- Status validation
- Satellite ID support
- Big-endian byte ordering

## Packet Structure

| Field | Format | Size |
|---|---|---|
| Satellite ID | B | 1 byte |
| Temperature | b | 1 byte |
| Voltage | H | 2 bytes |
| Status | B | 1 byte |

Total packet size: 5 bytes.

## How to Run

Run the following command in your terminal:

```bash
python main.py
```

## Future Improvements

- Reserved bytes
- Bitwise operations
- CCSDS Space Packet header
- Packet parsing
- Unit testing with pytest
