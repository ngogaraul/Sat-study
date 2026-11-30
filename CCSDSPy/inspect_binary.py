# Inspect the actual binary telemetry file

with open("Our_SAT.tlm", "rb") as file:
    raw_data = file.read()

print("Total file size:", len(raw_data), "bytes")

print("\nFirst 30 bytes:")
print(raw_data[:30].hex(" "))

print("\nFirst 30 bytes as decimal:")
print(list(raw_data[:30]))