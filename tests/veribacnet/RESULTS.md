# VeriBACnet results

The latest VeriBACnet run of this folder's project, summarised by hand from
that run's `report.json`. The run's own Results Folder (reports, packet
captures, wire logs) is not published: it holds the testing machine's network
addresses.

| | |
|---|---|
| Date | 2026-10-30 |
| Example | BACnet B-LSC (Life Safety Controller) Example - C++ v1.3.0 (`common/` 3.5.0), CAS BACnet Stack `6.x` @ `69b6249f` |
| Profile | B-LSC (BACnet Life Safety Controller) |
| Transport | BACnet/IP, UDP port 47835 |
| VeriBACnet | 0.20.0 (its test device uses CAS BACnet Stack 6.0.23.0) |
| Test plan | 180 BTL tests (ANSI/ASHRAE 135.1-2023) selected for the B-LSC profile |
| Result | **96 PASS · 9 FAIL · 0 ERROR · 75 SKIP** |

**Judged BTL-clean on BACnet/IP, with a star**: no failure or error is the
example's own fault, every other failure is tracked, and every skipped test has
a stated reason. The star means some of the functions the example exists for
were not measured by VeriBACnet in this run (below). See "What BTL-clean means"
in [README.md](README.md). This is not BTL certification.

The project now states the test-plan options this device claims (its writable
and commandable points, its writable recipient list, COV on Analog Input and
Life Safety Point objects, intrinsic life-safety alarming), so the test plan
grew from 159 to 180 tests (one more once Analog Input 1's Out_Of_Service
became writable).

**Measured coverage:** 105 of the 180 selected tests ran (96 passed, 9 failed). Eight of the failures are one test-script problem, not this device: the "no space for a subscription" test (9.10.2.3) fills Analog Input 1's subscription table and never cancels, so the SubscribeCOV tests that run after it are refused for lack of space (tracked). The ninth is the already-tracked 9.9.2.2 script. (The earlier 1 FAIL / 83 SKIP figures below the next sentence are from 2026-10-27.)
Of the 83 skipped, 33 wait on a test-tool or test-script fix (tracked), 28 need
an operator, 18 do not apply to this device (no Event Enrollment object, no
writable array, no restricted-range write, no analog
event object, no writable Tracking_Value, no object creation, deletion or
renaming over BACnet, and the deprecated DeviceCommunicationControl DISABLE
option is refused as its Protocol_Revision requires), and 4 are not set up: the
writable Mode test (this device's Accepted_Modes reads as an empty list, a known
CAS BACnet Stack limitation, see `TODO.md`), the Silenced and Operation_Expected
tests (they need an operator to raise or silence the alarm), and the chained
GetEventInformation test (it needs more active events than this device has).

**Fixed by this run:** Analog Input 1 now has a COV_Increment (1.0). It supports
COV subscriptions, and the standard requires the property on an Analog Input
that does. Notification Class 1's recipient list is now writable: a read-only
list would have to be a single unconfirmed local broadcast (clause 12.21), and
this example delivers its alarms confirmed to a named workstation, which stays
the default. Analog Input 1's Out_Of_Service is now writable: while it is TRUE
the object leaves the simulated sensor and a client can write its Present_Value
(clause 12.2), which lets VeriBACnet change the value itself and run the
change-of-value tests that used to need an operator. The CAS BACnet Stack moved
to `6.x` @ `69b6249f`.

**Measured now:** ReadProperty and ReadPropertyMultiple (all 24 tests passed),
WriteProperty and WritePropertyMultiple of values on the outputs and of Life
Safety Point 1's Mode (including the Write Support test and most
WritePropertyMultiple error tests), command prioritization on the outputs, COV
subscriptions and notifications on Analog Input 1 (subscription, notification,
changed-value notification for a Present_Value and a Status_Flags change,
8-hour lifetime and error tests passed), Who-Is and Who-Has (24 of 26 passed;
the other 2 need an operator), TimeSynchronization and UTCTimeSynchronization,
ReinitializeDevice (every unsupported state refused with an error),
GetEventInformation, the Read Support and EPICS consistency tests, the
Multi-state Input's State_Text, and two life-safety operation error tests.

**Not measured yet:** the life-safety operations themselves (AE-LS-B: the tests
need an operator, or name a Life Safety Zone 2 this device does not have),
alarm acknowledgement (AE-ACK-B: the tests need an operator or expected values
the tool does not derive), DeviceCommunicationControl disable-initiation
(DM-DCC-B: the tests can only trigger traffic through an Analog Value or Analog
Output, and the device correctly refuses COV on its output) and Who-Is initiation (DM-DDB-A: this example sends a Who-Is on
its own only at start-up). All of it is tracked. This example's own Wire Tests
cover these functions end to end: smoke latches the alarm, the confirmed alarm
reaches the operator workstation, it is silenced, acknowledged and reset, a
reset while the smoke is still there is refused, and a detector fault is
reported and cleared.

## Tests that did not pass

| Test | Result | Why |
|---|---|---|
| 9.9.2.2 LifeSafetyOperation which is Invalid given the Object's Current State | FAIL | The script sends the operation to Life Safety Point 3, which this device does not have, so the device correctly answers "unknown object". This device does refuse operations that are invalid in the current state (its Wire Tests show it). A test-script defect. |

## Skipped tests, by reason

| Tests | Why |
|---|---|
| 9.1.1.8 to .11, 9.1.1.15, 9.1.2.x and 7.3.1.11.1 (12) | These AcknowledgeAlarm tests compare against expected values the project has to state for each alarm; the test tool does not derive them. Tracked. |
| 9.10.1.4, .5, .7, .9, .11 and 9.24.1.6, .8, .9, .10 (9), 9.23.2.18, 9.23.2.20 | The change-of-value scripts only drive a value change on a network-writable Analog Value or Analog Output; this device does not offer COV on its output and correctly refuses it, while Analog Input 1 (which does) can only be changed through Out_Of_Service. The other two need an optional-functionality or time write fixture. Tracked. |
| 7.3.1.10.1, 7.3.2.21.3.1, .2, .4, .5, .6, .7 | The test tool cannot yet derive these Event_Enable and recipient-list scenarios from a project. Tracked. |
| 9.9.1.2 LifeSafetyOperation on a zone | The script names Life Safety Zones 1 and 2; this device has one zone. Tracked. |
| GetEventInformation automated companions (2) | They drive the test tool's own reference device's Analog Value, not this device. Tracked. |
| 28 tests (7.2.8, 7.3.1.1.1, 7.3.1.19.x, 7.3.1.20.x, 7.3.1.22.x, 8.2.3, 8.3.3, 9.9.1.1, 9.9.1.3, 9.1.1.1 to .6 and .14, 8.34.2, 9.27.1.1, 9.27.1.3, 9.32.1.12, 9.32.1.13, 7.3.2.10.8 to 7.3.2.10.10) | Need an operator; the run was unattended. |
| 18 tests (Event Enrollment, writable arrays, restricted ranges, analog event objects, writable Tracking_Value, object creation, deletion or renaming, writing NULL to a non-commandable Present_Value, the deprecated DISABLE option) | Need something this device does not have, by design. |
| 7.3.2.15.6, 7.3.2.15.7, 7.3.2.15.9, 9.8.6 | Not set up (see "Measured coverage" above). |

Five more B-LSC requirements have no VeriBACnet test script yet, so they were
not run: 7.3.1.11.3 and 7.3.1.11.4 Acked_Transitions tests, 8.4 and 8.5 event
notification initiation tests, and 9.9.2.4 LifeSafetyOperation with a request
value the object does not support.

DeviceCommunicationControl and ReinitializeDevice were tested without a
password: the example ships with none set (the password is a constant in
`main.cpp`, empty, not a command-line option).

No public issue has been opened for any of these.
