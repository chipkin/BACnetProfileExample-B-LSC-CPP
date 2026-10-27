#!/usr/bin/env python3
# SPDX-License-Identifier: CC0-1.0
# Public-domain example code (CC0) - see ../LICENSE.
"""B-LSC Wire Test: Notification Class 1's Recipient_List is writable.

    python3 tests/recipient_list_test.py [--exe build/BACnetExampleBLSC] [--port 47835]

Crimson's Recipient_List (135-2024 cl. 12.21.8) starts with one entry: the operator
workstation, Device 389107, Process Identifier 1, confirmed, every day, all day, every
transition. It is writable, because a read-only list would have to be the single unconfirmed
local-broadcast entry cl. 12.21 defines, and this example delivers its alarms confirmed to a
named workstation.

  1. The default list reads back as the one workstation entry.
  2. A WriteProperty of a two-entry list (the workstation plus Device 389108, Process
     Identifier 2, unconfirmed, to-offnormal only) is accepted and reads back unchanged.
  3. Writing the default back is accepted and reads back unchanged.
  4. The written list delivers: smoke raises the alarm, and the workstation receives the
     point's confirmed notification.

Exit code 0 = every check passed.
"""
import sys

import lsc_setup as setup
from lsc_setup import alarm_codec, wiretest
from wiretest import codec, record

ALARM = alarm_codec
OBJECT_TYPE_DEVICE = 8


def destination(device_instance, process_identifier, confirmed, transitions=(True, True, True)):
    """One BACnetDestination (cl. 21): all days, 00:00:00.00 - 23:59:59.99, the device choice."""
    transition_bits = sum(0x80 >> i for i, on in enumerate(transitions) if on)
    return (bytes([0x82, 0x01, 0xFE])                       # Valid_Days: BIT STRING, 7 bits, all set
            + bytes([0xB4, 0, 0, 0, 0])                    # From_Time 00:00:00.00
            + bytes([0xB4, 23, 59, 59, 99])                # To_Time 23:59:59.99
            + codec.context_object_id(0, OBJECT_TYPE_DEVICE, device_instance)   # Recipient: device [0]
            + codec.application_unsigned(process_identifier)
            + codec.application_boolean(confirmed)
            + bytes([0x82, 0x05, transition_bits]))        # Transitions: BIT STRING, 3 bits


DEFAULT_LIST = destination(setup.WORKSTATION_DEVICE_INSTANCE, 1, True)
TWO_ENTRY_LIST = DEFAULT_LIST + destination(setup.WORKSTATION_DEVICE_INSTANCE + 1, 2, False, (True, False, False))


def read_list(workstation, args):
    answer = workstation.read_property(args.port, *setup.CRIMSON, ALARM.PROPERTY_RECIPIENT_LIST)
    return answer, (answer.value_octets if answer.answered and answer.error is None else None)


def run(workstation, args):
    record("The panel binds Device 389107 (Crimson's recipient) from the workstation's I-Am",
           setup.announce(workstation, args), "Device_Address_Binding")

    answer, octets = read_list(workstation, args)
    record("Recipient_List reads the default: the workstation, Process Identifier 1, confirmed, always",
           octets == DEFAULT_LIST, octets.hex() if octets else answer.describe())

    for label, value in (("a two-entry list", TWO_ENTRY_LIST), ("the default back", DEFAULT_LIST)):
        written = workstation.write_property(args.port, *setup.CRIMSON, ALARM.PROPERTY_RECIPIENT_LIST, value)
        record(f"WriteProperty Recipient_List with {label} is accepted", written.acked, written.describe())
        answer, octets = read_list(workstation, args)
        record(f"  ... and reads back unchanged", octets == value, octets.hex() if octets else answer.describe())

    mark = workstation.mark()
    reply = setup.detector(args, "smoke")
    record("SIMULATION: smoke in front of the detector (test control channel)", reply == "ok", f"reply {reply!r}")
    alarm = workstation.wait_for_notification(
        setup.notification_from(setup.AMBER, ALARM.NOTIFY_TYPE_ALARM, ALARM.EVENT_STATE_LIFE_SAFETY_ALARM),
        setup.NOTIFICATION_WAIT, mark)
    record("The written list delivers: the workstation receives the point's alarm notification",
           alarm is not None, setup.waited(alarm))
    setup.detector(args, "quiet")


def main():
    args = setup.parser(__doc__).parse_args()
    controller = setup.start_controller(args)
    workstation = setup.workstation()
    try:
        run(workstation, args)
    finally:
        workstation.close()
        controller.stop()
        if not all(wiretest.results.RESULTS):
            controller.keep_log()
    return wiretest.summary()


if __name__ == "__main__":
    sys.exit(main())
