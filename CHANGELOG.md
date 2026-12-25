# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- Updated to CAS BACnet Stack 6.x `1cafa459` (6.4.0, 2026-12-25); no example code
  changed. The PICS Firmware Revision is now 6.4.0.0.
- **VeriBACnet project** refreshed on stack 6.4.0: 187 tests selected, was 180. The run on 2026-12-25 (VeriBACnet 0.22.0, unattended): 109 PASS, 78 SKIP, 0 FAIL.
  `tests/veribacnet/RESULTS.md` still describes an earlier run.

## [1.4.0] - 2026-12-09

### Added

- **`--dcc-password <string>`**: the DeviceCommunicationControl and
  ReinitializeDevice password, listed in `--help`. With one set, start-up
  prints that a password is required (never the password).
- **`tests/dcc_test.py`**: DeviceCommunicationControl and ReinitializeDevice
  with `--dcc-password` - a wrong or missing password is refused with
  PASSWORD_FAILURE, the right one accepted; disable-initiation keeps the
  controller answering, enable restores it; without `--dcc-password` no
  password is required.

### Changed

- **DeviceCommunicationControl and ReinitializeDevice check the password with
  the shared `CASExampleHelper::PasswordMatches()`**; the local
  `PasswordAccepted()` is removed. The password is no longer a constant in
  `main.cpp`: it is set with `--dcc-password` (default: none required).
- **The device clock (DM-TS-B / DM-UTC-B) keeps an offset from the host
  clock**, as the other examples in the series do: a time synchronization sets
  the offset, and `Local_Date` / `Local_Time` read the host clock plus the
  offset, so the clock keeps running after a sync instead of standing still.
  A wildcard date or time is ignored, and COLDSTART returns to the host clock.
- **The simulation's console lines start `Simulation:`** (was `SIMULATION:`),
  as in the rest of the series.
- `tests/discovery_test.py` describes the Network Port checks instead of
  citing tracker issue numbers. AGENTS.md's Run line lists `--dcc-password`
  and `--xml`.
- `common/` updated to 3.7.0 (shared password check, `--help` hook).
- Updated to CAS BACnet Stack 6.x `343774c8` (6.3.0, 2026-12-09). The PICS
  Firmware Revision is now 6.3.0.0, and the VeriBACnet project (device snapshot,
  EPICS and IUT description) is re-captured from the 6.3.0 build. Its
  life-safety fixes (RESET_ALARM clears a latched point; a zone reports its
  members in alarm or fault) are in the stack's own Life Safety Point/Zone
  handling, which this example does not use, so they change nothing here;
  Zone_Members (stack #2036) is still a gap. At 6.1.2 the stack's default build
  and the `STACK_OPTION_PROFILE_B_LSC` preset compile LifeSafetyOperation in;
  `CMakeLists.txt` still defines it.
- **Services beyond the profile are marked** (#6): ReadPropertyMultiple,
  WritePropertyMultiple, Time/UTCTimeSynchronization and ReinitializeDevice
  are not in B-LSC. README, PICS and `EnableServices()` in `main.cpp` now say
  so. The README "Build" section names the options a build with the 6.1.2
  `STACK_OPTION_PROFILE_B_LSC` preset needs for them
  (`STACK_OPTION_DM_RD_REINITIALIZE_DEVICE`, `STACK_OPTION_TIME_SYNCHRONIZATION`)
  and the object types to add; without them the example stops at start-up, and
  the error message now names the missing option. What the example does is
  unchanged.
- **README in the series order** (#6): "What is the B-LSC profile?", the
  device, the scenario (with what is simulated, and alarming, under it), what
  the example supports (BIBBs, services, object types), the rest. Verify's
  refused RESET is its own step.
- **Links to the stack documentation on bacnetstack.com** (#6): the B-LSC and
  B-ALSC profile pages, every BIBB in the table, building the examples and
  presets (with what `STACK_OPTION_PROFILE_B_LSC` leaves out), troubleshooting
  and debug logging, the new-device checklist, object types, serving property
  values, the property callbacks, the Network Port, the `BACnetStack_Tick()`
  lifecycle, DeviceCommunicationControl, ReinitializeDevice, COV and alarms,
  acting as a client and the device clock. The README's "What is BACnet?" now
  points to the BACnet primer.
- **The profile example table** links each profile to its bacnetstack.com page,
  and names the stack issues blocked examples wait on without linking them.
- **`main.cpp`** (#6): sections are numbered 1 to 11 by what they do (the old 1,
  1b, 2, 2b-2d and 3), and are named after what they do in this profile, not the
  example they came from. main() is about 110 lines: the setup steps are named
  functions in section 10 (`RegisterCallbacks()`, `EnableServices()`,
  `AddSensorOutputAndLifeSafetyObjects()`, `ConfigureLifeSafetyAlarming()`, ...)
  and the main loop's work is `RestartIfDue()` and `HandleKey()`. The stack
  calls and their order are unchanged. The property callback section is a short
  summary with a link, and the DeviceCommunicationControl section says what an
  unset `errorCode` sends at 6.1.2.
- **Plain words, no internal material** (#6): feature tags (F-REINIT,
  F-OUTPUTS, F-LIFESAFETY, ...), "canonical" copy notes, history notes, internal
  stack file names, private stack issue links, and undefined terms ("Peer",
  "Failure Mode", "Profile Function", "BACnet Surface", "Simulation", "Stack
  Pin") are gone from the code, README, TUTORIAL, PICS, `docs/objects.json`,
  TODO and the Wire Tests. Where the code came from is in AGENTS.md. TODO.md
  lists only open items. `docs/plan.md` (a stub) is removed.
- Each service is enabled with its own `BACnetStack_SetServiceEnabled` call and
  error message, as in the series template (B-SS-CPP), instead of a table and a
  loop.
- CI: the checkout no longer leaves the access token in `.git/config`
  (`persist-credentials: false`). The Wire Tests step's comment no longer uses
  internal terms.
- docs/PICS.md gives Firmware Revision 6.1.2.0, the stack this example is built
  on.

### Fixed

- `main.cpp` said it enabled "the services a B-LSC must execute" but also
  enabled five beyond the profile, and cited an internal runbook and stack
  issue (#6).
- `main.cpp` pointed to files and a README heading that do not exist
  (`docs/menu-keys.md`, `docs/colour-table.md`,
  `docs/deferred-restart-adoption.md`, README "The scenario"); TODO.md pointed to
  the series' `docs/GLOSSARY.md` (#6).
- DeviceCommunicationControl and ReinitializeDevice share one password check
  (`PasswordAccepted()`); DeviceCommunicationControl had its own loop.
- The Network Port's `APDU_Length` branch in `GetPropertyUnsignedInteger` is
  removed: the stack answers that property itself for a BACnet/IP port.
- The TUTORIAL said a forgotten `Object_Name` reads "undefined"; at 6.1.2 it
  reads `"Object <type>,<instance>"`.
- A failed `BACnetStack_UpdateValue` or start-up Who-Is now prints a warning
  instead of being ignored.
- **A time sync now moves the clock the stack reads.** `SetSystemTime` sets
  common/'s device clock (`CASExampleHelper::SetClockOffsetSeconds`), which
  common/ hands the stack as its system time, and Local_Date / Local_Time are
  served from it (`GetDeviceTime()`). The example kept an offset of its own that
  only Local_Date / Local_Time used, so after a sync the stack's own time stamps
  and COV subscription lifetimes stayed on the host clock. (Schedules and
  Calendars already followed the sync: they read Local_Date / Local_Time.)
- **The VeriBACnet project matches this build again**, so its 7.1.1 and 7.1.3
  pass (they failed). The device snapshot is re-captured; the EPICS and IUT
  description give Firmware_Revision 6.1.2.0 (they had 6.0.23.0), and the EPICS
  lists the Network Port's BBMD_Accept_FD_Registrations,
  BBMD_Broadcast_Distribution_Table and BBMD_Foreign_Device_Table, which stack
  6.1.2 lists on every BACnet/IP port it can make a BBMD (Table 12-71.3,
  footnote 4).

## [1.3.1] - 2026-11-02

Built on CAS BACnet Stack 6.x (`1e7dffe2b`).

### Changed

- **CAS BACnet Stack moved to 6.x `1e7dffe2b`.**
- **Vendored `common/` updated to 3.6.1** (see `common/CHANGELOG.md`). At this
  stack revision the example chooses the address of a broadcast the stack sends
  without a destination address, such as the I-Am that answers a Who-Is. Such a
  broadcast now also goes, as a unicast, to the last peer that sent from a UDP
  port other than the example's own, so a client on the same computer but on
  another port hears the answer. Only frames the stack addresses itself are
  copied (network layer messages, I-Am and I-Have); event notifications and a
  BBMD's forwarded broadcasts are not.
- **README**: links to the prebuilt release binaries, and the profile example
  table is the same in every example (each blocked example names its open stack
  issue).

### Fixed

- **VeriBACnet project files** (`tests/veribacnet/`) declared
  Application_Software_Version 1.2.0 while the device reported 1.3.0, so BTL test
  7.1.1 failed against the EPICS. They now declare the device's version. Project
  files only; no device change.

## [1.3.0] - 2026-10-27

Built on CAS BACnet Stack 6.x (69b6249f).

### Added

- **Analog Input 1 (Bronze) `Out_Of_Service` is writable.** While it is TRUE the
  object leaves the simulated sensor: `Status_Flags` carries OUT_OF_SERVICE and
  `Present_Value` becomes writable (cl. 12.2), so a client can change the reading
  and drive COV notifications without the up/down keys. COV subscribers are told
  after the write's SimpleACK. Writing FALSE returns the object to the sensor.
  Every other object's `Out_Of_Service` stays read-only.
- **`--deviceName <text>`**: sets the Device's Object_Name at start-up, like
  `--deviceID` sets its instance. Object_Name must be unique on a BACnet
  internetwork, so two units no longer have to share the built-in name. The
  default is unchanged (`Chipkin Example B-LSC`). A name must be 1 to 255 bytes
  with no control characters, otherwise the example warns and keeps the default.
  The name cannot be changed over the network.
- **Automated self-tests** `tests/out_of_service_test.py`,
  `tests/recipient_list_test.py` and `tests/configuration_test.py`.

### Changed

- **Notification Class 1's `Recipient_List` is writable** (cl. 12.21). The seeded
  entry (Device 389107, confirmed) stays the default; a management station can
  write the list, and the written list holds until the example restarts.
- **`--help` lists only the options the example reads.** It no longer lists
  `--dcc-password` (the password is `DCC_PASSWORD` in `main.cpp`). `--xml`, which
  was listed but did nothing, now prints each received and sent frame as XML.
- **SubscribeCOV accepts lifetimes up to 8 hours** (28800 s, was 1 hour), as
  DS-COV-B requires.
- **ReinitializeDevice START_BACKUP and START_RESTORE** (backup and restore are
  not supported) are answered with an Error (OPTIONAL_FUNCTIONALITY_NOT_SUPPORTED)
  instead of an Abort.
- **Self-tests** default to UDP port 47835 (was 47821).
- **Documentation**: PICS lists Database_Revision as 11 (one per object added at
  start-up), marks I-Am as executed as well as initiated (DM-DDB-A), lists Who-Is
  and the COV notifications as initiated, and lists Life Safety Point
  `Property_List`. The PICS objects tables cite the stack's property profiles.
- Vendored `common/` updated to 3.5.0 (see `common/CHANGELOG.md`).

### Fixed

- **Analog Input 1 now has `COV_Increment`** (reads 1.0), which cl. 12.2 requires
  on an Analog Input that supports COV reporting.
- **The Device's `Description` read as an empty string.** It was longer than the
  stack's 255-octet limit and was refused. It is now 235 characters, and the
  helper truncates to the limit.
- **Requests no longer go unanswered on Windows.** A request that arrived just as
  the socket's short receive timeout expired could be silently dropped. The
  receive loop now waits with `select()` (vendored `common/` 3.4.1).

## [1.2.0] - 2026-10-16

First tagged release: a B-LSC (Life Safety Controller) example with a working
simulated smoke detector, life safety operations and alarm reporting. Built on
CAS BACnet Stack 6.x (64b2cfac5, reports 6.0.23).

### Added

- **Simulated smoke detector** drives Life Safety Point 1 "Amber".
  `Tracking_Value` follows it; `Present_Value` latches `alarm` until a
  LifeSafetyOperation RESET; a detector fault shows as a fault state. Life Safety
  Zone 1 "Azure" rolls Amber up. The automated self-tests move the detector
  through a loopback-only control channel that is off unless
  `BLSC_SIMULATION_CONTROL_PORT` is set.
- **LifeSafetyOperation is executed** (AE-LS-B, K.2.13). SILENCE and UNSILENCE set
  `Silenced`; RESET and RESET_ALARM unlatch. A reset while the detector still
  sees smoke, a reset of an object that is not latched, and every RESET_FAULT are
  refused with OBJECT / INVALID_OPERATION_IN_THIS_STATE (cl. 13.13). An operation
  on the zone also operates its member; one with no object operates both.
  `Operation_Expected` is SILENCE while sounding and RESET once silenced.
- **Alarm and fault reporting** (ChangeOfLifeSafety and fault algorithms through
  Notification Class 1), AcknowledgeAlarm (AE-ACK-B), GetEventInformation
  (AE-INFO-B) and COV on Analog Input 1 and Life Safety Point 1 (DS-COV-B).
- ReadPropertyMultiple, WritePropertyMultiple, DeviceCommunicationControl,
  ReinitializeDevice (COLDSTART and WARMSTART), time synchronization
  (`Local_Date` and `Local_Time` served from the host clock), discovery and a
  start-up I-Am and Who-Is.
- Device `Number_Of_APDU_Retries` is 3, so a confirmed notification is retransmitted.
- **Automated self-tests** under `tests/` (Python standard library only) for
  discovery, the life safety scenario and fault handling.
- Documentation: `README.md`, `TUTORIAL.md` and `docs/PICS.md` (Annex A shape,
  objects and properties generated from `docs/objects.json`).

### Changed

- **Alarms go to a recipient.** Notification Class 1 names the operator workstation
  by device instance (389107), confirmed, instead of the local subnet broadcast.
- **`Present_Value` of Amber and Azure is read-only** (Table 12-18): only the
  detector and LifeSafetyOperation move it. `Mode` stays writable.
- **Protocol_Revision is 30.** Segmentation is supported in both directions.
- **Device renamed** from the placeholder "Rainbow" to "Chipkin Example B-LSC", so
  examples in this series can be told apart on one network.
- **Build**: the documented and released build compiles the stack from source with
  two commands (`cmake -B build -S .`, `cmake --build build --config Release`) on
  every platform. `CMakeLists.txt` defines
  `STACK_OPTION_DM_LSO_LIFE_SAFETY_OPERATION`; a prebuilt static or DLL stack
  library must be built with it (see the README "Build" section).
- `Application_Software_Version` and `Firmware_Revision` report the running build
  and linked stack version.

### Fixed

- **An alarm value of 2 raises LIFE_SAFETY_ALARM** (Event_State life-safety-alarm),
  as documented, instead of offnormal.
- **`Local_Date` and `Local_Time` read as values** instead of failing with
  value-not-initialized.

### Compatibility

- Known limitation: Life Safety Zone `Zone_Members` is always empty, because the
  customer interface cannot serve that constructed property. See `TODO.md`.
- Alarms now go to the workstation at Device 389107; change this in Notification
  Class 1 in `main.cpp` for your site.
