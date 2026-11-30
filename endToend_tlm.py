import numpy as np
import ccsdspy
from ccsdspy import PacketField, PacketArray

"""we define the telemetry packet structure"""


pkt = ccsdspy.FixedLength([ #This creates a packet definition in which the data field has a fixed size and layout.

    PacketField(
        name="status_flags", #status flags field
        data_type="uint",
        bit_length=32
    ),

    PacketField(
        name="temperature",  #temperature field
        data_type="uint",
        bit_length=20
    ),

    PacketField(
        name="OPMODE", #operating mode field
        data_type="uint",
        bit_length=3
    ),

    PacketField(
        name="SPACER", #This field is used to fill the remaining bits in the byte after the OPMODE field. It is a filler field that does not carry any meaningful data.
        data_type="fill",
        bit_length=1
    ),

    PacketField(
        name="VOLTAGE",
        data_type="int",
        bit_length=8
    ),

    PacketArray(  #we use PacketArray to define a field that contains an array of data. In this case, the SENSOR_GRID field is defined as a 32x32 array of unsigned integers, with each element occupying 16 bits.
        name="SENSOR_GRID",
        data_type="uint",
        bit_length=16,
        array_shape=(32, 32),
        array_order="C"
    )

])
'''Now we need to prepare the actual data the we want to encode into our defined telemetry packets'''
battery_voltage = np.array([8.5, 8.7]) #simulated voltage data/measurements from 2 packets
raw_voltage = (battery_voltage * 10).astype(np.int8) #convert voltage to raw format by multiplying by *100
operation_mode = np.array([2, 3]) #Simulated satellite operating modes
status_flags = np.array([0b00000001, 0b00000010], dtype=np.uint32) #Simulated status flags for 2 packets
temperature = np.array([25, 30], dtype=np.uint32) #Simulated temperature data for 2 packets
'''Simulated sensor array: a single packet with 32x32 sensor grid measurements.'''
sensor_grid =np.arange(2048).reshape(2,32, 32) #The np.arange(2048) function generates an array of integers from 0 to 2047, which is then reshaped into a 32x32 grid using the reshape() method.
# Convert sensor values to unsigned 16-bit integers
sensor_grid = sensor_grid.astype(np.uint16)


##Organise data for CCSDSPY so it gets to know which values belong to which fields in the pkt def
data = {
    "status_flags": status_flags,
    "temperature": temperature,
    "OPMODE": operation_mode,
    "SPACER": np.zeros(2, dtype=np.uint8),
    "VOLTAGE": raw_voltage,
    "SENSOR_GRID": sensor_grid
}

###Encoding and saving our telemetry data to a binary file.

pkt.to_file(
    "Our_SAT.tlm", ##name of the file to save the encoded telemetry data
    data=data,
    apid=100,
    seq_flag=3,
    pkt_type=0,
    sec_header_flag=0
)

print("Telemetry successfully encoded!")


""" LOAD AND DECODE TELEMETRY DATA FROM THE BINARY FILE """

result = pkt.load(
    "Our_SAT.tlm",
    include_primary_header=True
)

print("\nTELEMETRY DECODED SUCCESSFULLY!")


###Displaying our satellite telemetry
engineering_voltage = result["VOLTAGE"].astype(float) / 10.0

print("\n========== IMBONI_SAT TELEMETRY ==========")

for i in range(len(engineering_voltage)):

    print(f"\nTelemetry Packet {i + 1}")

    print("APID:", result["CCSDS_APID"][i])
    print("Sequence:", result["CCSDS_SEQUENCE_COUNT"][i])

    print("Status Flags:", int(result["status_flags"][i]))
    print("Temperature:", int(result["temperature"][i]), "°C")

    print("Battery Voltage:", engineering_voltage[i], "V")
    print("Operating Mode:", int(result["OPMODE"][i]))

    print("Sensor Grid Shape:", result["SENSOR_GRID"][i].shape)

print("\n==========================================")
