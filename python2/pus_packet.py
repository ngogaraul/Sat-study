"""CCSDS Space Packet (133.0-B) and ECSS PUS-C (70-41C) telemetry packet encoding."""

import struct
# Import the CRC routine used to append the packet checksum.
from .crc import crc16_ccitt

# PUS-C secondary-header format version.
PUS_VERSION_C = 2
# CCSDS primary-header space-packet version number.
CCSDS_VERSION = 0
# Packet type value for telemetry packets.
PKT_TYPE_TM = 0
# Indicates that a secondary header is present.
SEC_HDR_PRESENT = 1
# Sequence-grouping flags indicating the packet is standalone.
SEQ_FLAGS_STANDALONE = 0b11
# Two bytes are reserved for the trailing CRC.
CRC_SIZE_BYTES = 2

#define the function to encode a PUS-C telemetry 
def encode_pus_tm_packet(
    apid: int,
    seq_count: int, #sequence count of the packet for the given APID, 14 bits.it's role is to help the receiver detect missing packets and to identify the order of packets in a sequence.
    service_type: int, #service type helps to identify the type of service or operation that the packet is associated with. It is used to categorize packets based on their intended purpose or functionality.
    service_subtype: int, #it helps to further specify the particular operation or service within the broader service type. It allows for more granular identification of the packet's purpose.
    payload: bytes, #payload is the actual data that is being transmitted in the packet. It can contain any information relevant to the specific service or operation being performed.
    sc_time_seconds: int = 0, #it represents the on-board time in seconds. It is used to provide a timestamp for the packet, indicating when it was generated or transmitted. This can be important for synchronization and tracking purposes.
) -> bytes:
    """Encode a TM Space Packet with an 11-byte PUS-C secondary header and CRC-16."""
    # Combine PUS-C version bits with the zero-valued time-reference field.
    pus_version_and_time_ref = (PUS_VERSION_C << 4) | 0x0 #here we are shifting the PUS version to the left by 4 bits and combining it with a zero-valued time-reference field. The time-reference field is set to 0x0, indicating that there is no specific time reference associated with this packet. This combination creates a single byte that represents both the PUS version and the time-reference control bits, which will be included in the PUS-C secondary header of the telemetry packet.
    
    # Build the fixed 11-byte PUS-C secondary header in network byte order.
    #next we are constructing the pus-c secondary header for the telemetry packet. The secondary header consists of several fields that provide additional information about the packet. We are using the struct.pack function to pack these fields into a binary format in network byte order (big-endian). The format string "!BBBHH I" specifies the data types and sizes of the fields being packed. The fields being packed are:
    pus_sec_header = struct.pack(
        "!BBBHH I",
        pus_version_and_time_ref,  # PUS version and time-reference control bits.
        service_type & 0xFF,  # One-byte PUS service type.
        service_subtype & 0xFF,  # One-byte PUS service subtype.
        0,  # Message type counter.
        0,  # Destination identifier.
        sc_time_seconds & 0xFFFFFFFF,  # Truncate on-board time to 32 bits.
    )

    # The PUS secondary header and payload form the packet data field before CRC.
    data_without_crc = pus_sec_header + payload # Combine the PUS secondary header and payload.
    # CCSDS Packet Data Length = (total octets in Packet Data Field) - 1
    packet_data_length = (len(data_without_crc) + CRC_SIZE_BYTES) - 1 #this line calculates the length of the packet data field, which includes the PUS secondary header, the payload, and the CRC. The length is calculated by taking the total number of octets (bytes) in the data_without_crc (which is the combined length of the PUS secondary header and payload) and adding the size of the CRC (2 bytes). Finally, we subtract 1 from this total to get the Packet Data Length, as specified by the CCSDS standard. This value will be used in the primary header of the space packet to indicate how much data follows it.

    # Encode CCSDS primary-header word 1: version, packet type, header flag, and APID.
    #this next line constructs the first word of the CCSDS primary header. The primary header is a fixed-size header that precedes the packet data field and contains essential information about the packet. The first word of the primary header is composed of several fields, including the version number, packet type, header flag, and Application Process Identifier (APID).
    #in simple terms, this line is creating a 16-bit value (word1) that combines the CCSDS version number, packet type, header flag, and APID into a single value. The bitwise operations are used to position each field correctly within the 16 bits of word1. This word will be included in the primary header of the space packet.
   #we need like words to encode the primary header of the space packet. The first word (word1) contains the version number, packet type, header flag, and APID. The second word (word2) contains the sequence flags and sequence count. The third word (word3) contains the packet data length. These three words are combined to form the primary header of the space packet.
    word1 = (
        (CCSDS_VERSION << 13) #size of the version field is 3 bits, so we shift the CCSDS version number to the left by 13 bits to position it correctly within the 16-bit word. This ensures that the version number occupies the most significant bits of word1.
        | (PKT_TYPE_TM << 12) #the packet type field is 1 bit in size, so we shift the packet type value to the left by 12 bits to position it correctly within the 16-bit word. This ensures that the packet type occupies the next most significant bit of word1.
        | (SEC_HDR_PRESENT << 11) #sec hdr present field is 1 bit in size, so we shift the header flag value to the left by 11 bits to position it correctly within the 16-bit word. This ensures that the header flag occupies the next most significant bit of word1.
        | (apid & 0x07FF) #the APID field is 11 bits in size, so we use a bitwise AND operation with 0x07FF to ensure that only the least significant 11 bits of the APID value are included in word1. This ensures that the APID occupies the least significant bits of word1.
    )
    # Encode primary-header word 2: sequence flags and 14-bit sequence count.
    word2 = (SEQ_FLAGS_STANDALONE << 14) | (seq_count & 0x3FFF) #this line constructs the second word of the CCSDS primary header. The second word contains the sequence flags and the 14-bit sequence count. The sequence flags indicate how the packet is related to other packets in a sequence, and the sequence count is a unique identifier for the packet within that sequence.
    # Encode primary-header word 3: packet data length.
    word3 = packet_data_length & 0xFFFF #this line constructs the third word of the CCSDS primary header. The third word contains the packet data length, which indicates the total number of octets (bytes) in the packet data field, minus one. The bitwise AND operation with 0xFFFF ensures that only the least significant 16 bits of the packet data length are included in word3. This ensures that the packet data length occupies the entire 16 bits of word3.

    # Combine the six-byte primary header with the packet data field.
    packet_body = struct.pack("!HHH", word1, word2, word3) + data_without_crc #this line combines the three words of the primary header (word1, word2, and word3) with the packet data field (data_without_crc) to form the complete packet body. The struct.pack function is used to pack the three words into a binary format in network byte order (big-endian). The format string "!HHH" specifies that each word is a 16-bit unsigned integer (H). The resulting packet_body contains the complete space packet, including the primary header and the packet data field, but without the CRC checksum.
    # Calculate the CRC over the primary header and data field.
    checksum = crc16_ccitt(packet_body) #this line calculates the CRC-16-CCITT checksum for the entire packet body, which includes the primary header and the packet data field. The crc16_ccitt function is called with the packet_body as input, and it returns a 16-bit checksum value. This checksum is used to detect errors in the transmitted packet, ensuring data integrity during communication.
    # Append the two-byte CRC and return the complete space packet.
    return packet_body + struct.pack("!H", checksum) #this line appends the calculated CRC to the packet body and returns the complete space packet.