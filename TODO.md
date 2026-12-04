# TODO - B-LSC known gaps

At v1.3.1, CAS BACnet Stack `6.x` @ `1e7dffe2b` (6.0.23). Re-check every entry
whenever the stack version changes.

Everything B-LSC requires works: the life-safety scenario and each way it fails
are Wire Tests (`tests/README.md`). Item 1 is a stack limit; it is a
`[KNOWN GAP]` line in a Wire Test - reported on every run, not counted as a
failure.

## 1. Life Safety Zone 1 (Azure) Zone_Members cannot be set [KNOWN GAP]

Tracked by the stack team as stack #2036.

`Zone_Members` (cl. 12.16.26, required, a `BACnetLIST of BACnetDeviceObjectReference`)
"shall indicate which Life Safety Point and Life Safety Zone objects are members of the
zone". `main.cpp` rolls Life Safety Point 1 (Amber) up into Azure, so Zone_Members should
name Amber - but it reads as an **empty list**: the stack serves it, and its API has no
call that fills it.

**Evidence:** `tests/life_safety_test.py` reads it and reports
`[KNOWN GAP] Life Safety Zone 1's Zone_Members lists Life Safety Point 1, the member it
rolls up - stack #2036 ...; read value=None` on every run (the read succeeds with an
empty list). When the stack's API can set it the line prints `[GAP CLOSED]`: set the
members in `main.cpp` and turn it into a `record()` check.

## 2. The stack's own life-safety engine is not used

The stack has a Life Safety Point/Zone engine (Mode / Accepted_Modes, latching, zone
roll-up), but it is not part of the stack's API (stack #2036 again). So this example
holds Amber's and Azure's state itself (`LifeSafetyObjectState` in `main.cpp` section 2)
and applies the latching, silencing and reset rules in its own callbacks; the stack's
intrinsic `CHANGE_OF_LIFE_SAFETY` and `FAULT_LIFE_SAFETY` algorithms watch the
`Present_Value` those callbacks report. This works - the Wire Tests prove it - but:

- `Mode` is accepted unconditionally: the stack's API cannot set `Accepted_Modes`, and
  the stack's reading of cl. 12.15.13 with an empty `Accepted_Modes` would refuse every
  Mode write.
- A mode change does not run the algorithm's "transition on a pMode change" path
  (cl. 13.3.8), because nothing calls `UpdateValue` for `Mode`. Not tested.

For the same reason the stack 6.1.2 life-safety fixes (RESET_ALARM clears a latched
point; a zone reports its members in alarm or fault) change nothing in this example.

## 3. Not Wire-Tested

- **COV notifications** (DS-COV-B): Amber's and Bronze's `Present_Value` are subscribable
  and every detector change calls `UpdateValue`. The Wire Tests subscribe (8-hour
  lifetime, and one during Out_Of_Service) but none waits for the COV notification
  itself.
- **A silent recipient**: `Number_Of_APDU_Retries` is 3 and checked, but no test counts
  retransmissions.
- **UNSILENCE** and the audible/visual-only operations: implemented, not exercised.

## 4. Other limits

- **Nothing the network writes is kept across a restart.** The example holds its state in
  memory only: Notification Class 1's `Recipient_List` and Analog Input 1's
  `Out_Of_Service` return to their start-up values (Device 389107, confirmed; FALSE).
- **Backup and restore are not supported**: ReinitializeDevice START_BACKUP and
  START_RESTORE are answered with an Error (OPTIONAL_FUNCTIONALITY_NOT_SUPPORTED).
- **Services beyond the profile need stack options in a preset build.** ReinitializeDevice
  and Time/UTCTimeSynchronization are not part of B-LSC, so the stack's
  `STACK_OPTION_PROFILE_B_LSC` preset leaves them out; README.md "Build" lists the options
  to add.
