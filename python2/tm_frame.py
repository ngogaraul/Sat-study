"""CCSDS TM Transfer Frame (132.0-B) encoder and decoder."""

import struct
# Import the CRC routine used for transfer-frame FECF validation.
from .crc import crc16_ccitt

# Size of the primary transfer-frame header in bytes.
TM_HEADER_SIZE = 6
# Size of the trailing frame error control field in bytes.
FECF_SIZE = 2
# First-header-pointer value used when no packet starts in the frame data field.
NO_PACKET_START_FHP = 0x07FF


class TMFrameEncoder:
    """Pack queued Space Packets into fixed-size CCSDS TM Transfer Frames."""

    def __init__(self, scid: int, vcid: int, frame_size: int = 64):
        # Reject frames too small to hold the header, FECF, and at least one data byte.
        if frame_size < TM_HEADER_SIZE + FECF_SIZE + 1: #checks if the specified frame size is less than the minimum required size for a valid TM Transfer Frame. The minimum size is calculated by adding the sizes of the primary header (TM_HEADER_SIZE), the frame error control field (FECF_SIZE), and at least one byte of data. If the specified frame size is smaller than this minimum, it raises a ValueError to indicate that the frame size is insufficient.
            raise ValueError("frame_size must be large enough for header, FECF, and data.")
        # Store masked spacecraft and virtual-channel identifiers.
        self.scid = scid & 0x03FF #the spacecraft ID field is 10 bits in size, so we use a bitwise AND operation with 0x03FF to ensure that only the least significant 10 bits of the spacecraft ID value are included.
        self.vcid = vcid & 0x07 #the virtual-channel ID field is 3 bits in size, so we use a bitwise AND operation with 0x07 to ensure that only the least significant 3 bits of the virtual-channel ID value are included.
        # Store the configured fixed frame size.
        self.frame_size = frame_size #the frame_size parameter specifies the total size of the TM Transfer Frame in bytes. This value is stored as an instance variable (self.frame_size) for later use when building frames. It determines how many bytes will be allocated for the entire frame, including the primary header, data field, and frame error control field (FECF).
        # Initialize master-channel and virtual-channel frame counters.
        self.mc_frame_count = 0 #the master-channel frame counter is initialized to 0. This counter is used to keep track of the number of frames transmitted on the master channel. It is incremented each time a new frame is built and sent, and it wraps around to 0 after reaching its maximum value (255 for an 8-bit counter).
        self.vc_frame_count = 0 #the virtual-channel frame counter is also initialized to 0. This counter is used to keep track of the number of frames transmitted on the virtual channel. Similar to the master-channel frame counter, it is incremented with each new frame and wraps around after reaching its maximum value (255 for an 8-bit counter).
        # Initialize the outbound packet queue as a bytearray. this is for storing the bytes of the packets that are waiting to be packed into TM Transfer Frames. A bytearray is used because it allows for efficient appending and removal of bytes, which is useful for managing the queue of packets to be transmitted.
        self._tx_buffer = bytearray()
#this function is used to add a list of Space Packets (in bytes) to the outbound transmission buffer. It takes a list of packets as input and appends each packet's bytes to the _tx_buffer, which is a bytearray that holds the data to be packed into TM Transfer Frames. This allows the encoder to manage multiple packets and prepare them for transmission in a structured manner.
    def enqueue_packets(self, packets: list[bytes]) -> None: #it takes a list of packets as input and appends each packet's bytes to the _tx_buffer, which is a bytearray that holds the data to be packed into TM Transfer Frames. This allows the encoder to manage multiple packets and prepare them for transmission in a structured manner.
        """Append Space Packets to the outbound virtual-channel queue."""
        # Append every packet's bytes to the shared transmission buffer.
        for pkt in packets: #goes through each packet in the provided list of packets. For each packet, it appends the bytes of that packet to the _tx_buffer. This effectively queues the packets for later processing when building TM Transfer Frames. The loop ensures that all packets in the input list are added to the transmission buffer in the order they were provided.
            self._tx_buffer.extend(pkt)
#this is now the function that builds a single TM Transfer Frame from the queued packets in the transmission buffer. It constructs the frame header, fills the data field with packet bytes, calculates the frame error control field (FECF) using the CRC-16-CCITT algorithm, and returns the complete frame as a bytes object. The function also advances the frame counters for both master and virtual channels, ensuring that each frame has unique identifiers.
    def build_frame(self, ocf_present: bool = False) -> bytes:
        """Build one fixed-length TM Transfer Frame with FECF and advance counters."""
        # Calculate how much frame data can hold in the data field.
        data_field_len = self.frame_size - TM_HEADER_SIZE - FECF_SIZE #this line calculates the length of the data field in the TM Transfer Frame. The total frame size (self.frame_size) is reduced by the sizes of the primary header (TM_HEADER_SIZE) and the frame error control field (FECF_SIZE) to determine how many bytes are available for the actual data payload. This value (data_field_len) will be used to extract the appropriate number of bytes from the transmission buffer when building the frame.
        # Point to the first queued packet byte, or mark that no packet starts here.
        first_header_ptr = 0 if len(self._tx_buffer) > 0 else NO_PACKET_START_FHP #this line sets the first-header pointer (first_header_ptr) based on whether there are any bytes in the transmission buffer (_tx_buffer). If there are bytes in the buffer (len(self._tx_buffer) > 0), it means that a packet starts in this frame, so first_header_ptr is set to 0, indicating that the first byte of the data field corresponds to the start of a packet. If the buffer is empty, it means no packet starts in this frame, so first_header_ptr is set to NO_PACKET_START_FHP (0x07FF), which is a special value indicating that there is no packet starting in this frame. This pointer is used in the TM Transfer Frame header to inform the receiver about the location of packet headers within the frame.

        # Take up to one data field's worth of bytes from the transmission buffer.
        chunk = bytes(self._tx_buffer[:data_field_len]) #this line extracts a chunk of bytes from the transmission buffer (_tx_buffer) to fill the data field of the TM Transfer Frame. It takes a slice of the buffer starting from the beginning (index 0) up to the length of the data field (data_field_len). The extracted bytes are converted to an immutable bytes object (chunk) that will be included in the frame's data field. This allows the encoder to prepare a portion of the queued packet data for transmission in the current frame.
        # Remove the bytes copied into the frame.
        del self._tx_buffer[: len(chunk)] #this line removes the bytes that were just copied into the chunk from the transmission buffer (_tx_buffer). It deletes the slice of the buffer that corresponds to the length of the chunk (len(chunk)). This effectively updates the transmission buffer by removing the bytes that have already been included in the current TM Transfer Frame, ensuring that only the remaining bytes are left for future frames.
        # Pad an incomplete data field with fill bytes.
        if len(chunk) < data_field_len:#this line checks if the length of the chunk (the bytes extracted for the data field) is less than the calculated data field length (data_field_len). If this condition is true, it means that there are not enough bytes in the transmission buffer to completely fill the data field of the TM Transfer Frame. In such cases, padding is required to ensure that the data field reaches its fixed size.
            chunk = chunk + (b"\x00" * (data_field_len - len(chunk))) #this line pads the chunk with fill bytes (0x00) to ensure that it reaches the required data field length (data_field_len). It calculates the number of fill bytes needed by subtracting the current length of the chunk (len(chunk)) from the desired data field length. The expression (b"\x00" * (data_field_len - len(chunk))) creates a bytes object containing the necessary number of zero bytes. These fill bytes are then concatenated to the end of the chunk, resulting in a complete data field that meets the fixed size requirement for the TM Transfer Frame.

        # Transfer-frame version number is zero for this encoder.
        tf_version = 0 #this line sets the transfer-frame version number (tf_version) to 0. In the CCSDS TM Transfer Frame standard, the version number is a field in the frame header that indicates the version of the transfer frame format being used. By setting it to 0, this encoder specifies that it is using the first version of the transfer frame format. This value will be included in the frame header when constructing the TM Transfer Frame.
        # Set the OCF flag when an operational-control field is present.
        ocf_flag = 1 if ocf_present else 0 #this line sets the operational-control-field (OCF) flag (ocf_flag) based on the input parameter ocf_present. If ocf_present is True, it indicates that an operational-control field is present in the frame, and ocf_flag is set to 1. If ocf_present is False, it indicates that there is no operational-control field, and ocf_flag is set to 0. This flag will be included in the frame header to inform the receiver about the presence or absence of the OCF in the TM Transfer Frame.
        # Encode word 1 with version, spacecraft ID, virtual-channel ID, and OCF flag.
        word1 = (tf_version << 14) | (self.scid << 4) | (self.vcid << 1) | ocf_flag #this line constructs the first word (word1) of the TM Transfer Frame header. It combines several fields into a single 16-bit value using bitwise operations. The fields included are:
        # Encode both 8-bit frame counters into word 2.
        word2 = ((self.mc_frame_count & 0xFF) << 8) | (self.vc_frame_count & 0xFF) #this line constructs the second word (word2) of the TM Transfer Frame header. It combines the master-channel frame counter (mc_frame_count) and the virtual-channel frame counter (vc_frame_count) into a single 16-bit value using bitwise operations. The master-channel frame counter is masked with 0xFF to ensure it is treated as an 8-bit value, and it is shifted left by 8 bits to occupy the most significant byte of word2. The virtual-channel frame counter is also masked with 0xFF to ensure it is treated as an 8-bit value, and it occupies the least significant byte of word2. This allows both counters to be included in a single word in the frame header.
        # Encode and mask the first-header pointer.
        word3 = first_header_ptr & 0xFFFF #this line constructs the third word (word3) of the TM Transfer Frame header. It takes the first-header pointer (first_header_ptr) and applies a bitwise AND operation with 0xFFFF to ensure that only the least significant 16 bits are included in word3. This is important because the first-header pointer is a 16-bit field that indicates the offset to the first packet header within the data field of the frame. By masking it with 0xFFFF, we ensure that any higher-order bits are discarded, and only the relevant 16 bits are used in the frame header.

        # Combine the primary header and data field before checksum calculation.
        header_and_data = struct.pack("!HHH", word1, word2, word3) + chunk #this line combines the three words of the TM Transfer Frame header (word1, word2, and word3) with the data field (chunk) to create a complete byte sequence representing the frame's header and data. The struct.pack function is used to pack the three header words into a binary format in network byte order (big-endian), specified by the format string "!HHH", which indicates that each word is a 16-bit unsigned integer. The resulting byte sequence (header_and_data) contains both the header and the data field, ready for checksum calculation and final frame assembly.
        # Calculate the frame error control field over the header and data.
        fecf = crc16_ccitt(header_and_data) #this line calculates the frame error control field (FECF) for the TM Transfer Frame. It uses the crc16_ccitt function to compute a 16-bit CRC checksum over the combined header and data field (header_and_data). The resulting checksum value (fecf) is used to detect errors in the transmitted frame, ensuring data integrity during communication. This FECF will be appended to the end of the frame before it is sent.

        # Advance and wrap the master-channel frame counter.
        self.mc_frame_count = (self.mc_frame_count + 1) & 0xFF #this line increments the master-channel frame counter (mc_frame_count) by 1 and applies a bitwise AND operation with 0xFF to ensure that it wraps around to 0 after reaching its maximum value of 255. This is important because the master-channel frame counter is an 8-bit field, and it can only represent values from 0 to 255. By wrapping the counter, we ensure that it continues to function correctly as new frames are built and transmitted, allowing for proper tracking of the number of frames sent on the master channel.
        # Advance and wrap the virtual-channel frame counter.
        self.vc_frame_count = (self.vc_frame_count + 1) & 0xFF #this line increments the virtual-channel frame counter (vc_frame_count) by 1 and applies a bitwise AND operation with 0xFF to ensure that it wraps around to 0 after reaching its maximum value of 255. Similar to the master-channel frame counter, the virtual-channel frame counter is also an 8-bit field, and it can only represent values from 0 to 255. By wrapping the counter, we ensure that it continues to function correctly as new frames are built and transmitted, allowing for proper tracking of the number of frames sent on the virtual channel.

        # Append the FECF and return the complete fixed-size TM frame.
        return header_and_data + struct.pack("!H", fecf) #this line appends the calculated frame error control field (FECF) to the combined header and data field (header_and_data) to create the complete TM Transfer Frame. The struct.pack function is used to pack the FECF value into a binary format in network byte order (big-endian), specified by the format string "!H", which indicates that it is a 16-bit unsigned integer. The resulting byte sequence represents the entire TM Transfer Frame, including the header, data field, and FECF, ready for transmission.

#this function is used to decode a TM Transfer Frame. It validates the frame's integrity by checking the FECF (Frame Error Control Field) and unpacks the header fields and data field into a dictionary for easy access. The function raises a ValueError if the frame is too short or if the FECF does not match the computed value, ensuring that only valid frames are processed.
def decode_tm_frame(frame: bytes) -> dict:
    """Validate FECF and unpack TM Transfer Frame header fields and data field."""
    # Reject frames that cannot contain both the header and FECF.
    if len(frame) < TM_HEADER_SIZE + FECF_SIZE: #this line checks if the length of the input frame (frame) is less than the minimum required size for a valid TM Transfer Frame. The minimum size is calculated by adding the sizes of the primary header (TM_HEADER_SIZE) and the frame error control field (FECF_SIZE). If the frame is shorter than this minimum, it cannot contain both the header and FECF, and therefore it is considered invalid. In such cases, a ValueError is raised to indicate that the frame is too short to be processed.
        raise ValueError("Frame is shorter than minimum TM Transfer Frame size.")

    # Read the FECF from the final two bytes.
    received_fecf = struct.unpack("!H", frame[-FECF_SIZE:])[0] #this line extracts the received frame error control field (FECF) from the input frame (frame). It takes the last two bytes of the frame (frame[-FECF_SIZE:]) and unpacks them as a 16-bit unsigned integer using struct.unpack with the format string "!H", which specifies network byte order (big-endian). The unpacked value is stored in the variable received_fecf, which will be compared to the computed FECF to validate the integrity of the frame.
    # Recalculate the FECF over the header and data field.
    computed_fecf = crc16_ccitt(frame[:-FECF_SIZE]) #this line calculates the expected frame error control field (FECF) for the input frame (frame) by computing a 16-bit CRC checksum over the header and data field. It takes all bytes of the frame except for the last two bytes (frame[:-FECF_SIZE]), which contain the received FECF, and passes them to the crc16_ccitt function. The resulting computed FECF is stored in the variable computed_fecf, which will be compared to the received FECF to validate the integrity of the frame.
    # Compare the received checksum with the calculated checksum.
    if received_fecf != computed_fecf: #this line checks if the received frame error control field (FECF) does not match the computed FECF. If the two values are not equal, it indicates that there is a mismatch between the received checksum and the calculated checksum, suggesting that the frame may have been corrupted during transmission. In such cases, a ValueError is raised to indicate that there is an FECF mismatch, providing both the received and expected FECF values in hexadecimal format for debugging purposes.
        raise ValueError(
            f"FECF mismatch: got 0x{received_fecf:04X}, expected 0x{computed_fecf:04X}"
        )

    # Unpack the three 16-bit header words.
    word1, word2, word3 = struct.unpack("!HHH", frame[:TM_HEADER_SIZE]) #this line unpacks the three 16-bit header words from the input frame (frame). It takes the first six bytes of the frame (frame[:TM_HEADER_SIZE]) and unpacks them as three 16-bit unsigned integers using struct.unpack with the format string "!HHH", which specifies network byte order (big-endian). The unpacked values are stored in the variables word1, word2, and word3, which represent the individual fields of the TM Transfer Frame header. These words will be further decoded to extract specific header information such as version, spacecraft ID, virtual-channel ID, and frame counters.
    # Decode each field and return the data field as a spaced hexadecimal string.
    return {
        "tf_version": (word1 >> 14) & 0x03,  # Transfer-frame version.
        "scid": (word1 >> 4) & 0x03FF,  # Spacecraft identifier.
        "vcid": (word1 >> 1) & 0x07,  # Virtual-channel identifier.
        "ocf_flag": word1 & 0x01,  # Operational-control-field presence flag.
        "mc_frame_count": (word2 >> 8) & 0xFF,  # Master-channel frame counter.
        "vc_frame_count": word2 & 0xFF,  # Virtual-channel frame counter.
        "first_header_ptr": word3,  # Offset to the first packet header.
        "data_field_hex": frame[TM_HEADER_SIZE:-FECF_SIZE].hex(" "),  # Frame payload bytes.
        "fecf_valid": True,  # The FECF matched, so validation succeeded.
    }