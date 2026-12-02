# Demonstration entry point for encoding PUS packets and framing TM data.
from .pus_packet import encode_pus_tm_packet
from .tm_frame import TMFrameEncoder, decode_tm_frame


def main() -> None:
    # Encode the first telemetry packet with service 3/subservice 25.
    pkt1 = encode_pus_tm_packet(
        apid=101,  # Application process identifier for packet 1.
        seq_count=1,  # Sequence count for packet 1.
        service_type=3,  # PUS housekeeping/reporting service.
        service_subtype=25,  # Specific housekeeping parameter report subtype.
        payload=b"\x01\x02\x03\x04\x05\x06",  # Example packet payload.
        sc_time_seconds=100,  # Example on-board time value.
    )
    # Encode the second telemetry packet with service 5/subservice 1.
    pkt2 = encode_pus_tm_packet(
        apid=102,  # Application process identifier for packet 2.
        seq_count=2,  # Sequence count for packet 2.
        service_type=5,  # PUS event-reporting service.
        service_subtype=1,  # Informative event report subtype.
        payload=b"\xAA\xBB\xCC\xDD\xEE\xFF",  # Example packet payload.
        sc_time_seconds=101,  # Example on-board time value.
    )

    # Configure a transfer-frame encoder for SCID 0x1A5, VCID 0, and 64-byte frames.
    encoder = TMFrameEncoder(scid=0x1A5, vcid=0, frame_size=64)
    # Queue both encoded space packets for transfer-frame generation.
    encoder.enqueue_packets([pkt1, pkt2])

    # Build the first frame from the queued packet data.
    frame0 = encoder.build_frame()
    # Display the resulting frame size.
    print("Frame 0 length:", len(frame0))
    # Decode the frame and display its header, data field, and validation result.
    print("Frame 0 decoded:", decode_tm_frame(frame0))


if __name__ == "__main__":
    # Run the demonstration only when this module is executed directly.
    main()