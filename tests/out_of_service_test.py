#!/usr/bin/env python3
# SPDX-License-Identifier: CC0-1.0
# Public-domain example code (CC0) - see ../LICENSE.
"""B-LSC Wire Test: Analog Input 1 "Bronze" has a writable Out_Of_Service.

    python3 tests/out_of_service_test.py [--exe build/BACnetExampleBLSC] [--port 47835]

Analog Input 1's Out_Of_Service (135-2024 cl. 12.2) is writable, and while it is TRUE the
object's Present_Value is writable too (cl. 12.2: Present_Value "shall be writable when
Out_Of_Service is TRUE"). A client can therefore change the reading, and so drive COV
notifications and the OUT_OF_SERVICE Status_Flags bit, without the sensor.

  1. Out_Of_Service reads FALSE and is listed in the Property_List.
  2. A write of Present_Value while Out_Of_Service is FALSE is refused (write-access-denied).
  3. Writing Out_Of_Service TRUE is accepted; it reads TRUE and Status_Flags has the
     OUT_OF_SERVICE bit set.
  4. While out of service, Present_Value accepts a write and reads it back (a COV
     subscription is accepted first; the notification itself is measured by the BTL run).
  5. Writing Out_Of_Service FALSE is accepted; Present_Value is the sensor's reading again
     (21.5) and the Status_Flags bit is clear.
  6. Every other input and output still refuses a write to Out_Of_Service.

Exit code 0 = every check passed.
"""
import argparse
import sys
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY))

import wiretest  # noqa: E402  (the vendored harness at the repository root)
from wiretest import codec, record, summary  # noqa: E402

DEVICE_INSTANCE = 389007
BRONZE = (wiretest.OBJECT_TYPE_ANALOG_INPUT, 1)
SENSOR_READING = 21.5                       # main.cpp: g_analogInput1Value at start-up
WRITTEN_VALUE = 42.5
STATUS_FLAGS_OUT_OF_SERVICE_BIT = 3         # BACnetStatusFlags: in-alarm, fault, overridden, out-of-service
ERROR_CLASS_PROPERTY = 2
ERROR_CODE_WRITE_ACCESS_DENIED = 40
OTHERS = [(wiretest.OBJECT_TYPE_BINARY_INPUT, 1), (wiretest.OBJECT_TYPE_ANALOG_OUTPUT, 1),
          (wiretest.OBJECT_TYPE_BINARY_OUTPUT, 1)]
SERVICE_SUBSCRIBE_COV = 5
COV_PROCESS_IDENTIFIER = 58


def parser():
    arguments = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    arguments.add_argument("--exe", default=str(wiretest.default_exe(REPOSITORY, "BACnetExampleBLSC")),
                           help="path to BACnetExampleBLSC (default: build/BACnetExampleBLSC)")
    arguments.add_argument("--port", type=int, default=47835,
                           help="the life safety controller's UDP port (default 47835)")
    return arguments


def read(client, port, reference, property_identifier):
    answer = client.read_property(port, *reference, property_identifier, timeout=2.0)
    ok = answer.answered and answer.frame.pdu_type == wiretest.PDU_COMPLEX_ACK
    return answer, (answer.value if ok else None)


def describe(answer):
    return answer.describe()


def main():
    args = parser().parse_args()
    device = wiretest.start(args.exe, ["--port", args.port], "B-LSC")
    client = wiretest.Client(retries=1)
    try:
        answer, value = read(client, args.port, BRONZE, codec.PROPERTY_OUT_OF_SERVICE)
        record("Analog Input 1 Out_Of_Service reads FALSE at start-up", value is False, describe(answer))
        answer, property_list = read(client, args.port, BRONZE, wiretest.PROPERTY_PROPERTY_LIST)
        listed = wiretest.decoded_values(answer.value_octets) if answer.answered and answer.value_octets else []
        record("Out_Of_Service is in Analog Input 1's Property_List", codec.PROPERTY_OUT_OF_SERVICE in listed)

        refused = client.write_property(args.port, *BRONZE, codec.PROPERTY_PRESENT_VALUE,
                                        codec.application_real(WRITTEN_VALUE))
        record("Present_Value write while Out_Of_Service is FALSE is refused with write-access-denied",
               refused.error == (ERROR_CLASS_PROPERTY, ERROR_CODE_WRITE_ACCESS_DENIED), describe(refused))

        accepted = client.write_property(args.port, *BRONZE, codec.PROPERTY_OUT_OF_SERVICE,
                                         codec.application_boolean(True))
        record("Writing Out_Of_Service TRUE is accepted", accepted.acked, describe(accepted))
        answer, value = read(client, args.port, BRONZE, codec.PROPERTY_OUT_OF_SERVICE)
        record("Out_Of_Service reads TRUE", value is True, describe(answer))
        answer, flags = read(client, args.port, BRONZE, codec.PROPERTY_STATUS_FLAGS)
        record("Status_Flags has the OUT_OF_SERVICE bit set",
               isinstance(flags, list) and len(flags) > STATUS_FLAGS_OUT_OF_SERVICE_BIT
               and flags[STATUS_FLAGS_OUT_OF_SERVICE_BIT], describe(answer))

        subscribed = client.request(lambda invoke_id: wiretest.confirmed_request(
            invoke_id, SERVICE_SUBSCRIBE_COV,
            wiretest.context_unsigned(0, COV_PROCESS_IDENTIFIER) + wiretest.context_object_id(1, *BRONZE)
            + wiretest.context_boolean(2, False) + wiretest.context_unsigned(3, 60)), args.port)
        record("SubscribeCOV on Analog Input 1 is accepted", subscribed.acked, describe(subscribed))

        written = client.write_property(args.port, *BRONZE, codec.PROPERTY_PRESENT_VALUE,
                                        codec.application_real(WRITTEN_VALUE))
        record("Present_Value write while Out_Of_Service is TRUE is accepted", written.acked, describe(written))
        answer, value = read(client, args.port, BRONZE, codec.PROPERTY_PRESENT_VALUE)
        record(f"Present_Value reads back {WRITTEN_VALUE}", value == WRITTEN_VALUE, describe(answer))

        back = client.write_property(args.port, *BRONZE, codec.PROPERTY_OUT_OF_SERVICE,
                                     codec.application_boolean(False))
        record("Writing Out_Of_Service FALSE is accepted", back.acked, describe(back))
        answer, value = read(client, args.port, BRONZE, codec.PROPERTY_PRESENT_VALUE)
        record(f"Present_Value is the sensor's reading again ({SENSOR_READING})", value == SENSOR_READING,
               describe(answer))
        answer, flags = read(client, args.port, BRONZE, codec.PROPERTY_STATUS_FLAGS)
        record("Status_Flags OUT_OF_SERVICE bit is clear again",
               isinstance(flags, list) and len(flags) > STATUS_FLAGS_OUT_OF_SERVICE_BIT
               and not flags[STATUS_FLAGS_OUT_OF_SERVICE_BIT], describe(answer))

        for reference in OTHERS:
            denied = client.write_property(args.port, *reference, codec.PROPERTY_OUT_OF_SERVICE,
                                           codec.application_boolean(True))
            record(f"Out_Of_Service of object type {reference[0]} instance {reference[1]} is still read-only",
                   denied.error is not None, describe(denied))
    finally:
        client.close()
        device.stop()
    return summary()


if __name__ == "__main__":
    sys.exit(main())
