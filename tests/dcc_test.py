#!/usr/bin/env python3
# SPDX-License-Identifier: CC0-1.0
# Public-domain example code (CC0) - see ../LICENSE.
"""B-LSC Wire Test: DeviceCommunicationControl and ReinitializeDevice, with a password
(DM-DCC-B, DM-RD-B).

    python3 tests/dcc_test.py [--exe build/BACnetExampleBLSC] [--port 47835]

Cl. 16.1.1.3.1: "If the 'Password' parameter is invalid or absent when a password is
required ... an Error-PDU with 'Error Class' = SECURITY and 'Error Code' =
PASSWORD_FAILURE shall be issued." Cl. 16.1.2: with DISABLE_INITIATION "the responding
BACnet-user shall discontinue the initiation of messages except for I-Am requests
issued in accordance with the Who-Is service procedure" - it stops initiating, and
keeps answering. The plain DISABLE (stop answering too) is deprecated, and a device at
Protocol_Revision 30 refuses it. ReinitializeDevice checks the same password.

What it checks is what a management station sees:

    1. When it fails: DISABLE_INITIATION with a wrong password, and with none ->
       SECURITY / PASSWORD_FAILURE each time; the deprecated DISABLE with the right
       password -> SERVICES / SERVICE_REQUEST_DENIED; ReinitializeDevice WARMSTART with
       a wrong password -> SECURITY / PASSWORD_FAILURE. The controller still answers.
    2. DISABLE_INITIATION with the right password -> SimpleACK, and the console says
       so; a ReadProperty and a Who-Is are still answered ("disable initiation", not
       "disable").
    3. ENABLE with the right password -> SimpleACK; the controller answers as before.
    4. ReinitializeDevice WARMSTART with the right password -> SimpleACK, and the
       controller restarts.
    5. Started without --dcc-password, the controller requires none: a request with
       no password is accepted.

Exit code 0 = every check passed.
"""
import sys

import lsc_setup as setup  # first: it puts the vendored wiretest/ on sys.path
import wiretest
from wiretest import PROPERTY_PRESENT_VALUE, alarm, record

PASSWORD = "olive"   # started with --dcc-password olive
ANALOG_INPUT = (wiretest.OBJECT_TYPE_ANALOG_INPUT, 1)   # "Bronze"
SECURITY_PASSWORD_FAILURE = (alarm.ERROR_CLASS_SECURITY, alarm.ERROR_CODE_PASSWORD_FAILURE)
SERVICES_SERVICE_REQUEST_DENIED = (alarm.ERROR_CLASS_SERVICES, alarm.ERROR_CODE_SERVICE_REQUEST_DENIED)


def dcc(client, args, enable_disable, password=None):
    return client.device_communication_control(args.port, enable_disable, password)


def reinitialize(client, args, password=None):
    return client.request(lambda invoke_id: wiretest.codec.reinitialize_device_request(
        invoke_id, wiretest.REINITIALIZE_WARMSTART, password), args.port)


def answers(client, args):
    """True if the controller still answers a ReadProperty (Analog Input 1 Present_Value)."""
    return client.read_property(args.port, *ANALOG_INPUT, PROPERTY_PRESENT_VALUE).ok


def with_password(args, client):
    example = setup.start_controller(args, options=["--dcc-password", PASSWORD])
    try:
        record("Started with --dcc-password: the console says a password is required (and not what it is)",
               "require a password (--dcc-password)" in example.output() and PASSWORD not in example.output())

        # 1. When it fails.
        answer = dcc(client, args, alarm.DCC_DISABLE_INITIATION, "wrong")
        record("When it fails: DISABLE_INITIATION, wrong password -> SECURITY / PASSWORD_FAILURE",
               answer.error == SECURITY_PASSWORD_FAILURE, answer.describe())
        answer = dcc(client, args, alarm.DCC_DISABLE_INITIATION)
        record("When it fails: DISABLE_INITIATION, no password -> SECURITY / PASSWORD_FAILURE",
               answer.error == SECURITY_PASSWORD_FAILURE, answer.describe())
        answer = dcc(client, args, alarm.DCC_DISABLE, PASSWORD)
        record("When it fails: DISABLE (deprecated), right password -> SERVICES / SERVICE_REQUEST_DENIED",
               answer.error == SERVICES_SERVICE_REQUEST_DENIED, answer.describe())
        answer = reinitialize(client, args, "wrong")
        record("When it fails: ReinitializeDevice WARMSTART, wrong password -> SECURITY / PASSWORD_FAILURE",
               answer.error == SECURITY_PASSWORD_FAILURE, answer.describe())
        record("... and after the refusals the controller still answers a ReadProperty", answers(client, args))

        # 2. Disable initiation: still answering.
        answer = dcc(client, args, alarm.DCC_DISABLE_INITIATION, PASSWORD)
        record("DISABLE_INITIATION with the right password -> SimpleACK", answer.acked, answer.describe())
        record("... the console shows the request", "DeviceCommunicationControl: disable-initiation" in example.output())
        record("... a ReadProperty is still answered", answers(client, args))
        record("... a Who-Is is still answered with an I-Am (cl. 16.1.2 exempts it)",
               client.who_is(args.port, setup.DEVICE_INSTANCE, attempts=3, timeout=1.0) is not None)

        # 3. Enable.
        answer = dcc(client, args, alarm.DCC_ENABLE, PASSWORD)
        record("ENABLE with the right password -> SimpleACK", answer.acked, answer.describe())
        record("... the console shows the request", "DeviceCommunicationControl: enable" in example.output())
        record("... and the controller answers a ReadProperty", answers(client, args))

        # 4. ReinitializeDevice with the right password.
        answer = reinitialize(client, args, PASSWORD)
        record("ReinitializeDevice WARMSTART with the right password -> SimpleACK", answer.acked, answer.describe())
        restarted = wiretest.wait_until(lambda: "Restart: complete" in example.output(), 5.0)
        record("... the controller restarts (the console says so)", restarted)
    finally:
        example.stop()
        if not all(wiretest.results.RESULTS):
            example.keep_log()


def without_password(args, client):
    example = setup.start_controller(args)
    try:
        answer = dcc(client, args, alarm.DCC_ENABLE)
        record("Started without --dcc-password: ENABLE with no password -> SimpleACK (none required)",
               answer.acked, answer.describe())
    finally:
        example.stop()
        if not all(wiretest.results.RESULTS):
            example.keep_log()


def main():
    args = setup.parser(__doc__).parse_args()
    client = setup.client()        # retries a lost request, visibly
    try:
        with_password(args, client)
        without_password(args, client)
    finally:
        client.close()
    return wiretest.summary()


if __name__ == "__main__":
    sys.exit(main())
