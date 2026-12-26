# BACnet B-LSC (Life Safety Controller) - C++ example

A tutorial example showing how to implement the BACnet **B-LSC (Life Safety
Controller)** device profile, in C++, using the
[CAS BACnet Stack](https://store.chipkin.com/services/stacks/bacnet-stack). A
simulated smoke detector raises a **life-safety alarm**; the device latches it,
sends it, confirmed, to an operator workstation, and lets the operator
**silence**, **acknowledge** and - once the smoke has gone - **reset** it.

**[Download a prebuilt binary](https://github.com/chipkin/BACnetProfileExample-B-LSC-CPP/releases)**
(Windows and Linux x64) - or build it yourself, see [Build](#build) below.

- **[TUTORIAL.md](TUTORIAL.md)** - how to extend this example and how to review
  it for conformance. Read it when you start turning this into your own device.
- **[docs/PICS.md](docs/PICS.md)** - the Protocol Implementation Conformance
  Statement: every object, every property, and who answers it.
- **[tests/](tests/README.md)** - the [Wire Tests](#wire-tests) that check the
  scenario and each way it fails, from outside the example, over BACnet/IP.

> **Versions:** this document describes **example v1.4.0**, built and
> verified against the **CAS BACnet Stack** (`submodules/cas-bacnet-stack` @
> `1cafa459b`, reporting **6.4.0**), at **Protocol_Revision 30**, with the
> vendored `common/` helper at **v3.7.0** and `wiretest/` at **v0.7.0**.
> Running the example prints the first three - if what it prints disagrees
> with this line, trust the program and check `CHANGELOG.md`.

> **Known gaps at stack `6.x` @ `1e7dffe2b`** (details in [TODO.md](TODO.md);
> the Wire Tests report the first as a `[KNOWN GAP]`):
>
> - **Zone_Members is always empty.** Azure rolls up Amber, but the stack's API
>   has no way to list Amber in `Zone_Members` (tracked by the stack team as
>   stack #2036).
> - **The stack's own life-safety engine is not part of its API** (stack #2036
>   again), so this example holds Amber's and Azure's state itself and `Mode` is
>   accepted without an `Accepted_Modes` check.
>
> Both are still open at stack 6.4.0. The 6.1.2 life-safety fixes (RESET_ALARM
> clears a latched point; a zone reports its members in alarm or fault) are in
> the stack's own Life Safety Point/Zone handling, which this example does not
> use: it keeps its own latch and zone roll-up (`main.cpp` section 2), so they
> change nothing here.

## What is the B-LSC (Life Safety Controller) profile?

**B-LSC**, defined in Annex L.5.2 of ANSI/ASHRAE 135-2024: "A B-LSC device
performs life safety alarm detection and control. It supports life safety
objects." It generates life-safety alarms and directs them to recipients,
executes life-safety operations (silence, reset), keeps a list of
unacknowledged alarms, and tells the other recipients when an alarm has been
acknowledged. The
[B-ALSC](https://bacnetstack.com/documentation/profiles/b-alsc/) (Advanced Life
Safety Controller) adds an Event Log, scheduling and a recipient list another
device may change.

More: [the B-LSC profile](https://bacnetstack.com/documentation/profiles/b-lsc/) on
bacnetstack.com, and [all the profiles](https://bacnetstack.com/profiles/).

## The device this example creates

```
Device 389007  "Chipkin Example B-LSC"   (Vendor 389 - Chipkin Automation Systems)
    ├── Analog Input  1       "Bronze"      sensor (REAL, deg C); COV-subscribable; Out_Of_Service writable
    ├── Binary Input  1       "Emerald"     read-only sensor (active/inactive)
    ├── Multi-State Input 1   "Hot Pink"    read-only sensor (state 1..3)
    ├── Analog Output 1       "Chartreuse"  writable, commandable (REAL)
    ├── Binary Output 1       "Fuchsia"     writable, commandable (0/1)
    ├── Multi-State Output 1  "Indigo"      writable, commandable (state 1..3)
    ├── Life Safety Point 1   "Amber"       the smoke detector (simulated input); latches alarm; COV-subscribable
    ├── Life Safety Zone 1    "Azure"       the detector's zone; rolls Amber up (Zone_Members empty - see above)
    ├── Notification Class 1  "Crimson"     sends Amber's/Azure's alarms, confirmed, to Device 389107
    └── Network Port 1        "Vermilion"   the BACnet/IP port (required)
```

Amber, Azure and Crimson are the life-safety objects; the sensors and outputs
are the same as in the other controller examples of the series.

## The scenario: a smoke alarm an operator silences, acknowledges and resets

This example does each part of the profile against a client - an operator
workstation, or the Python client in [`tests/`](tests/README.md):

1. **Smoke.** The detector (Life Safety Point 1 "Amber") sees smoke:
   `Tracking_Value` goes to `alarm`, `Present_Value` **latches** `alarm`, and
   its zone (Life Safety Zone 1 "Azure") follows.
2. **The alarm goes to a recipient.** The stack's `CHANGE_OF_LIFE_SAFETY`
   algorithm puts both objects in the `LIFE_SAFETY_ALARM` event state and
   sends a **ConfirmedEventNotification** to the operator workstation, which
   Notification Class 1 "Crimson" names by **device instance** (389107) - the
   stack finds its address from the workstation's I-Am.
3. **The operator handles it.** `LifeSafetyOperation` **SILENCE** silences the
   sounders (`Silenced`, `Operation_Expected` moves to `RESET`);
   **AcknowledgeAlarm** acknowledges it and every recipient gets an
   `ACK_NOTIFICATION`; when the smoke has cleared `Tracking_Value` returns to
   `quiet` but the alarm stays latched until **RESET**, and then the return to
   normal is notified too.

**When it fails**, the client is told, and the Wire Tests check each case:

- **RESET while the detector still sees smoke is refused** - `OBJECT` /
  `INVALID_OPERATION_IN_THIS_STATE` (cl. 13.13.1.3.1, 13.13.2) - and the
  alarm stays latched. So is a RESET of an object that is not latched.
- **A detector fault** (its head pulled off its base) gives `Reliability`
  `MULTI_STATE_FAULT`, the `FAULT` status flag and the `FAULT` event state,
  notified to the workstation (the `FAULT_LIFE_SAFETY` algorithm, cl. 13.4).
  An operator cannot `RESET_FAULT` it away; repairing the detector clears it.
- **An alarm nobody acknowledges stays listed** by GetEventInformation after
  it has returned to normal.

### What is simulated

**The smoke detector.** There is no detector loop card here: what the detector
reads (`quiet`, `smoke`, `fault`) is a variable in `main.cpp` (section 3, "The
smoke detector simulation"), and none of it is BACnet code. Only the Wire Tests
move it, through a **loopback-only test control channel**
([`simulation/SimulationControl.h`](simulation/SimulationControl.h)) that is
off unless the environment variable `BLSC_SIMULATION_CONTROL_PORT` names a UDP
port - it is not a command-line option, and nothing on the BACnet network can
reach it. A real product deletes `simulation/` and feeds
`ApplyDetectorReading()` from its detector inputs. Everything a BACnet client
sees - the objects, the latching, the alarms, the operations - is real BACnet
behaviour of this example and the CAS BACnet Stack.

### Life-safety alarming (AE-LS-B, AE-ACK-B, AE-INFO-B)

The stack's intrinsic `CHANGE_OF_LIFE_SAFETY` and `FAULT_LIFE_SAFETY`
algorithms watch Amber's and Azure's `Present_Value`, which `main.cpp` holds
and latches itself; the stack's LifeSafetyOperation service hands each SILENCE
or RESET to the example, which decides whether it fits the object's state. The
stack keeps the acknowledgement state, answers GetEventInformation and sends
the `ACK_NOTIFICATION`.

More: [COV, alarms and trends](https://bacnetstack.com/documentation/using-the-stack/cov-alarms-trends/)
and [AE-LS-B](https://bacnetstack.com/documentation/bibbs/ae-ls-b/) on
bacnetstack.com.

## What this example supports

The example implements every BIBB the B-LSC profile requires (the B-LSC
column of the Annex L.5 table). It also executes five BIBBs **beyond the
profile**, marked below: ReadPropertyMultiple, WritePropertyMultiple, the two
time synchronizations and ReinitializeDevice. A device that claims B-LSC may
offer them; the stack's B-LSC preset does not compile the last three in (see
[Build](#build)).

### BIBBs (BACnet Interoperability Building Blocks)

| BIBB | Description | Supported |
|---|---|:--:|
| [DS-RP-B](https://bacnetstack.com/documentation/bibbs/ds-rp-b/) | Data Sharing - ReadProperty - B | ✅ |
| [DS-RPM-B](https://bacnetstack.com/documentation/bibbs/ds-rpm-b/) | Data Sharing - ReadPropertyMultiple - B | ✅ beyond the profile |
| [DS-WP-B](https://bacnetstack.com/documentation/bibbs/ds-wp-b/) | Data Sharing - WriteProperty - B | ✅ |
| [DS-WPM-B](https://bacnetstack.com/documentation/bibbs/ds-wpm-b/) | Data Sharing - WritePropertyMultiple - B | ✅ beyond the profile |
| [DS-COV-B](https://bacnetstack.com/documentation/bibbs/ds-cov-b/) | Data Sharing - COV - B | ✅ |
| [AE-LS-B](https://bacnetstack.com/documentation/bibbs/ae-ls-b/) | Life-safety notifications; silence and reset operations | ✅ Wire Tested |
| [AE-ACK-B](https://bacnetstack.com/documentation/bibbs/ae-ack-b/) | Accept AcknowledgeAlarm | ✅ Wire Tested |
| [AE-INFO-B](https://bacnetstack.com/documentation/bibbs/ae-info-b/) | Answer GetEventInformation | ✅ Wire Tested |
| [DM-DDB-A](https://bacnetstack.com/documentation/bibbs/dm-ddb-a/), [DM-DDB-B](https://bacnetstack.com/documentation/bibbs/dm-ddb-b/) | Who-Is/I-Am (answer + initiate) | ✅ |
| [DM-DOB-B](https://bacnetstack.com/documentation/bibbs/dm-dob-b/) | Who-Has/I-Have | ✅ |
| [DM-DCC-B](https://bacnetstack.com/documentation/bibbs/dm-dcc-b/) | DeviceCommunicationControl | ✅ |
| [DM-TS-B](https://bacnetstack.com/documentation/bibbs/dm-ts-b/) / [DM-UTC-B](https://bacnetstack.com/documentation/bibbs/dm-utc-b/) | Time synchronisation (sets `Local_Date` / `Local_Time`) | ✅ beyond the profile |
| [DM-RD-B](https://bacnetstack.com/documentation/bibbs/dm-rd-b/) | ReinitializeDevice | ✅ beyond the profile (cold/warm start) |

### Services (executed / B-side)

| Service | Notes |
|---------|-------|
| ReadProperty / ReadPropertyMultiple | DS-RP-B / DS-RPM-B (beyond the profile). |
| WriteProperty / WritePropertyMultiple | The commandable outputs, Amber's/Azure's `Mode`, Crimson's `Recipient_List`, Bronze's `Out_Of_Service` (DS-WP-B / DS-WPM-B, beyond the profile). Amber's/Azure's `Present_Value` is read-only (Table 12-18): `write-access-denied`. |
| SubscribeCOV | Bronze's and Amber's `Present_Value` (DS-COV-B); Bronze's `COV_Increment` is 1.0. A client can drive Bronze's value: write `Out_Of_Service` TRUE, then `Present_Value`. |
| ConfirmedEventNotification | Sent to Device 389107 when Amber/Azure change event state, retried up to `Number_Of_APDU_Retries` (3) times (AE-LS-B). |
| LifeSafetyOperation | Silence / unsilence (audible, visual, both) and reset (AE-LS-B). See [Build](#build) for the stack option it needs. |
| AcknowledgeAlarm | The stack sends the `ACK_NOTIFICATION` (AE-ACK-B). |
| GetEventInformation | Active and unacknowledged events (AE-INFO-B). |
| Who-Is / I-Am, Who-Has / I-Have | DM-DDB-A,B / DM-DOB-B. I-Am and Who-Is are also broadcast at start-up. |
| DeviceCommunicationControl | Enable / disable-initiation, checking the password set with `--dcc-password` (DM-DCC-B). |
| ReinitializeDevice | Cold/warm start; SimpleACKs then actually restarts (DM-RD-B, beyond the profile). |
| TimeSynchronization / UTCTimeSynchronization | Sets the device clock that `Local_Date` / `Local_Time` read (DM-TS-B / DM-UTC-B, beyond the profile). |

More: [DeviceCommunicationControl](https://bacnetstack.com/documentation/using-the-stack/device-communication-control/),
[ReinitializeDevice](https://bacnetstack.com/documentation/using-the-stack/reinitialize-device/)
and [the device clock](https://bacnetstack.com/documentation/platforms/time/)
on bacnetstack.com.

### Object types

| Object type | Instance | Name |
|-------------|:--------:|------|
| Device | 389007 | Chipkin Example B-LSC |
| Analog Input | 1 | Bronze |
| Binary Input | 1 | Emerald |
| Multi-State Input | 1 | Hot Pink |
| Analog Output | 1 | Chartreuse |
| Binary Output | 1 | Fuchsia |
| Multi-State Output | 1 | Indigo |
| Life Safety Point | 1 | Amber |
| Life Safety Zone | 1 | Azure |
| Notification Class | 1 | Crimson |
| Network Port | 1 | Vermilion |

Every required property of every object, and who answers it, is in
[docs/PICS.md](docs/PICS.md). More: [object types](https://bacnetstack.com/documentation/objects/)
on bacnetstack.com.

## Requires the CAS BACnet Stack (licensed product)

This example **builds against the CAS BACnet Stack, which is a commercial
Chipkin product** - it is not free or open source, and there is no
public/trial build. The stack is referenced here as the **private** git
submodule `submodules/cas-bacnet-stack`; you can only fetch and build it once
you have a CAS BACnet Stack license and access to that repository.

**To get the CAS BACnet Stack (and access to build this example), contact
Chipkin:** <https://store.chipkin.com/services/stacks/bacnet-stack> or
sales@chipkin.com.

You do not need a stack licence to *read* this example's own source: every
file outside `submodules/` is CC0 public domain (see [LICENSE](LICENSE)).
The licence is what lets you *build* it.

## What's in this repository

This is a **self-contained** project. It ships:

- `main.cpp` - the example device. Section 3 is the smoke-detector simulation.
- `simulation/` - the Wire Tests' loopback-only test control channel to the
  simulated detector (off unless `BLSC_SIMULATION_CONTROL_PORT` is set; a real
  product deletes it).
- `common/` - the shared helper (UDP, callbacks, CLI, keyboard) vendored in.
- `CMakeLists.txt` - the build, the same on Windows, Linux, and macOS. It also
  turns on the stack's LifeSafetyOperation service (see [Build](#build)).
- `docs/PICS.md` - the conformance statement.
- `docs/objects.json` - source for `docs/PICS.md`'s generated object tables.
- `TODO.md` - the known gaps, with their evidence.
- `tests/` - the [Wire Tests](#wire-tests), and `wiretest/`, the shared Python
  harness they are written against (vendored, like `common/`).
- `submodules/cas-bacnet-stack/` - the **CAS BACnet Stack as a git submodule**
  (private; requires a license - see above). Its sources are compiled into
  the executable, so there is no library or DLL to build, ship, or install.

## Prerequisites

- A C++17 compiler (MSVC, GCC, or Clang).
- CMake >= 3.15.
- Git (to fetch the stack submodule).
- Python 3 (standard library only) to run the Wire Tests.

### Windows

- **C++ compiler** - install
  [Visual Studio Community](https://visualstudio.microsoft.com/downloads/)
  (free) and select the **"Desktop development with C++"** workload.
- **CMake** - from <https://cmake.org/download/>, or `winget install Kitware.CMake`.

### Linux / macOS

- Debian/Ubuntu: `sudo apt install build-essential cmake git`
- macOS: `xcode-select --install` and `brew install cmake`

## Build

CMake only, and the same two commands on every platform:

```bash
git clone --recursive https://github.com/chipkin/BACnetProfileExample-B-LSC-CPP.git
cd BACnetProfileExample-B-LSC-CPP

cmake -B build -S .
cmake --build build --config Release
```

Already cloned without `--recursive`? Run `git submodule update --init --recursive`
first - the build needs the stack submodule.

> **The first build takes a few minutes** - it compiles the entire CAS
> BACnet Stack (~600 source files) into the executable. Rebuilds after that
> are incremental and take seconds.

If your CAS BACnet Stack lives somewhere other than the bundled submodule,
point CMake at it: `cmake -B build -S . -D CAS_STACK_DIR=/path/to/cas-bacnet-stack`.

More: [Building the examples](https://bacnetstack.com/documentation/getting-started/building-the-examples/)
and [stack presets](https://bacnetstack.com/documentation/configuration/presets/)
on bacnetstack.com. This example builds with the stack's default options (the
full target, which has every service and object type). For a smaller build,
`STACK_OPTION_TARGET_EMBEDDED` with the `STACK_OPTION_PROFILE_B_LSC` preset
turns on the services B-LSC requires (LifeSafetyOperation included) and the
Life Safety Point, Life Safety Zone and Notification Class object types. It
does not turn on the services this example offers beyond B-LSC. Add:

- `STACK_OPTION_DM_RD_REINITIALIZE_DEVICE` - ReinitializeDevice (DM-RD-B);
- `STACK_OPTION_TIME_SYNCHRONIZATION` - TimeSynchronization and
  UTCTimeSynchronization (DM-TS-B, DM-UTC-B).

Without them the example stops at start-up with
`Error: Failed to enable the ReinitializeDevice (DM-RD-B, beyond B-LSC) ...`;
or delete those services from `EnableServices()` in `main.cpp`.
ReadPropertyMultiple and WritePropertyMultiple are in every build and need no
option. Choose the other object types yourself:
`STACK_OPTION_OBJECT_TYPE_ANALOG_INPUT`, `_BINARY_INPUT`, `_MULTISTATE_INPUT`,
`_ANALOG_OUTPUT`, `_BINARY_OUTPUT`, `_MULTISTATE_OUTPUT` and `_NETWORK_PORT`,
with `STACK_OPTION_DATA_LINK_LAYER_IPV4`.

**LifeSafetyOperation needs a stack build option.** AE-LS-B executes
LifeSafetyOperation, and the stack compiles that service only when
`STACK_OPTION_DM_LSO_LIFE_SAFETY_OPERATION` is defined. The stack's default
build and the `STACK_OPTION_PROFILE_B_LSC` preset both define it, and
`CMakeLists.txt` defines it too. If you link a prebuilt stack library instead
(`-D CAS_BACNET_STACK_LINK=STATIC` or `DLL`), build that library with the
default options, or with the B-LSC preset and the options above. A stack built
without it makes the example stop at start-up with
`Error: Failed to enable the LifeSafetyOperation (AE-LS-B) ...` rather than
advertise a service it cannot execute.

## Run

```bash
# Linux / macOS
./build/BACnetExampleBLSC

# Windows
.\build\Release\BACnetExampleBLSC.exe
```

Expected output (captured from a real build, here with `--port 48065`):

```
BACnet B-LSC (Life Safety Controller) Example - C++ v1.4.0
CAS BACnet Stack version: 6.4.0.0
Common helper (common/) version: 3.7.0
FYI: Listening for BACnet/IP on UDP port 48065 (Network Port 1).
TX 21 bytes to 192.168.3.255:48065 (broadcast) (Network Port 1) - Unconfirmed: I-Am
TX 8 bytes to 192.168.3.255:48065 (broadcast) (Network Port 1) - Unconfirmed: Who-Is
FYI: Device 389007 ("Chipkin Example B-LSC") ready. Vendor ID 389. Press 'h' for help.
RX 21 bytes from 192.168.3.64:48065 (Network Port 1) - Unconfirmed: I-Am
TX 20 bytes to 192.168.3.255:48065 (broadcast) (Network Port 1) - Unconfirmed: Who-Is DNET=65535
```

The first two `TX` lines are the start-up I-Am the device broadcasts to
announce itself and the start-up Who-Is (DM-DDB-A). Both go to the **local
subnet broadcast** address (computed from the Network Port's interface), not
the global `255.255.255.255`. The `RX ... I-Am` is the device hearing its own
broadcast. The `Who-Is DNET=65535` is the stack looking for **Device 389107**,
the operator workstation Notification Class 1 sends alarms to: until a device
with that instance answers (or announces itself with an I-Am) the alarms have
nowhere to go. As clients talk to the device you'll see `RX ... bytes from ...`
and `TX ... bytes to ...` lines showing the traffic.

The device listens on UDP **47808** (BACnet/IP). Allow that port through your
firewall. To use a different port, pass `--port` (see below).

> **A wall of red `Error:` lines at start-up is expected and is not your
> bug** - it is the stack's own debug logging (the device hearing its own
> broadcast I-Am, and a one-time BACnet/SC UUID notice).
> [TUTORIAL.md](TUTORIAL.md#troubleshooting) explains both. More: [Troubleshooting](https://bacnetstack.com/documentation/getting-started/troubleshooting/)
> and [debug logging](https://bacnetstack.com/documentation/using-the-stack/debug-logging/)
> on bacnetstack.com.

### Command-line options

| Option | Default | Meaning |
|--------|---------|---------|
| `--port <n>` | `47808` | UDP port to listen on (BACnet/IP). |
| `--deviceID <n>` | `389007` | The device's BACnet instance number (BACnet requires this to be configurable). |
| `--deviceName <text>` | `Chipkin Example B-LSC` | The Device object's `Object_Name`, 1..255 bytes, no control characters. It must be unique across the BACnet internetwork, so give every unit its own (BACnet requires it to be configurable, like the instance). An invalid value prints a warning and keeps the default. |
| `--dcc-password <string>` | none | Require this password on DeviceCommunicationControl and ReinitializeDevice. Prints a `FYI: ... require a password` line at start-up (never the password). |
| `--xml` | off | Print every received and sent BACnet message as an indented XML block instead of a one-line summary (very verbose; for protocol debugging). |
| `--help`, `-h` | - | Show usage and exit. |
| `--version` | - | Print the example, stack, and `common/` helper versions, then exit. |

### Interactive commands

While the example runs, these keys are available:

| Key | Action |
|-----|--------|
| `h` | Show the version information and this command list. |
| `q` | Quit. |
| up arrow | Increase Analog Input 1 (`Bronze`) by 1.1 (also feeds its COV subscribers). |
| down arrow | Decrease Analog Input 1 (`Bronze`) by 1.1 (also feeds its COV subscribers). |

There is no detector key. The simulated smoke detector is moved through the
loopback test control channel, which is off unless you start the example with
`BLSC_SIMULATION_CONTROL_PORT` set (Linux:
`BLSC_SIMULATION_CONTROL_PORT=47809 ./build/BACnetExampleBLSC`). Then send it
one plain-text UDP datagram per command, from the same host:

| Command | Reply | The detector |
|---------|-------|--------------|
| `detector smoke` | `ok` | sees smoke - Amber and Azure go to alarm and latch |
| `detector quiet` | `ok` | the smoke has cleared / the head is back on its base |
| `detector fault` | `ok` | its head is pulled off its base |
| `detector` | `detector <smoke\|quiet\|fault>` | (just reports) |

For example, on Linux: `echo -n "detector smoke" | nc -u -w1 127.0.0.1 47809`.

## Verify

Use a BACnet client such as the
[**CAS BACnet Explorer**](https://store.chipkin.com/products/tools/cas-bacnet-explorer):

1. **Discover** - send a **Who-Is**. The device replies with **I-Am** from
   instance **389007** (vendor **389**). It also broadcasts an I-Am and a
   Who-Is at start-up.
2. **Browse the object model** - ten objects besides the Device, including
   Life Safety Point "Amber" and Life Safety Zone "Azure"; `Protocol_Revision`
   returns `30`. Every property each object lists in its `Property_List` reads
   as a value (the Wire Tests check this).
3. **Read the inputs and outputs** - ReadProperty every required property of
   Bronze, Emerald, Hot Pink, Chartreuse, Fuchsia and Indigo and confirm they
   answer. WriteProperty a commandable output's `Present_Value` at a
   priority, re-read it and its `Priority_Array`, then write `NULL` to
   relinquish and confirm it falls back to `Relinquish_Default`.
4. **Life-safety alarming** - give your client the device instance **389107**
   (or write your client into Crimson's `Recipient_List`), start the example
   with the test control channel on, and send `detector smoke`. Your client
   receives a `CHANGE_OF_LIFE_SAFETY` ConfirmedEventNotification (to
   `life-safety-alarm`) for Amber and for Azure. Silence it with
   LifeSafetyOperation `silence`, acknowledge it, send `detector quiet`, and
   reset it with LifeSafetyOperation `reset`.
   [tests/life_safety_test.py](tests/life_safety_test.py) does exactly this.
5. **A reset that is refused** - repeat step 4, but send LifeSafetyOperation
   `reset` before `detector quiet`: it is refused with `OBJECT` /
   `INVALID_OPERATION_IN_THIS_STATE`, and the alarm stays latched.
6. **Device management** - DeviceCommunicationControl
   `disable-initiation`/`enable`; ReinitializeDevice `COLDSTART` (confirm a
   SimpleACK, then that the device actually restarts and re-announces with
   an I-Am); TimeSynchronization / UTCTimeSynchronization are accepted.

For a property-by-property review against the conformance statement, see
[TUTORIAL.md](TUTORIAL.md) and [docs/PICS.md](docs/PICS.md).

## Wire Tests

The **Wire Tests** are the checks above, automated: Python scripts that start the
example and act as a BACnet client, talking to it over BACnet/IP (UDP) from
outside, as a real controller would. Python 3 standard library only. They start
the example with its test control channel on, play the **operator workstation**
(Device 389107), and play the physical world through the control channel. Each
check fails when the function it checks is removed (see `tests/README.md`).

| Script | What it proves |
|--------|----------------|
| `discovery_test.py` | Who-Is, `Object_List`, a ReadProperty of every property every object lists, `Database_Revision` (11), and a SubscribeCOV with an 8-hour lifetime. |
| `configuration_test.py` | The command line: `--deviceID` and `--deviceName` configure the Device's instance and Object_Name (Who-Is, ReadProperty, Who-Has; a WriteProperty of the name is refused; the name's limits), and `--help` lists exactly the options the example reads. |
| `life_safety_test.py` | **What a B-LSC is for.** Smoke -> latched alarm -> ConfirmedEventNotifications to Device 389107 (and not to a stranger) -> GetEventInformation -> RESET refused while the smoke is there -> SILENCE -> AcknowledgeAlarm + ACK_NOTIFICATION -> smoke clears, the latch holds -> RESET -> return to normal. When it fails: reset refused (twice), an unacknowledged alarm stays listed. Zone_Members: `[KNOWN GAP]`. |
| `recipient_list_test.py` | Notification Class 1's `Recipient_List` is writable: a written list reads back unchanged and still delivers the alarm. |
| `out_of_service_test.py` | Analog Input 1's `Out_Of_Service` is writable: `Present_Value` is refused until it is TRUE, then accepted and read back; FALSE returns the sensor reading. |
| `dcc_test.py` | DeviceCommunicationControl and ReinitializeDevice with `--dcc-password`: a wrong or missing password is refused with PASSWORD_FAILURE, the right one accepted; disable-initiation keeps the controller answering, enable restores it; with no `--dcc-password`, no password is required. |
| `fault_test.py` | A detector fault -> Reliability `MULTI_STATE_FAULT`, `FAULT` flag and event state, to-fault notification; `RESET_FAULT` refused; repaired -> return to normal. |

Run them all:

```bash
python3 tests/run_wire_tests.py --exe build/BACnetExampleBLSC          # Linux/macOS
python tests\run_wire_tests.py --exe build\Release\BACnetExampleBLSC.exe   # Windows
```

It ends with `ALL WIRE TESTS PASSED` (exit 0). A `[KNOWN GAP]` line is a stack
limit, listed in [TODO.md](TODO.md). The example uses `--port` and `--port` + 1
(the control channel). [tests/README.md](tests/README.md) says what each check
proves.

## The BACnet profile example series

<!-- PROFILE-TABLE:BEGIN (the same table is in every example repository: change them all together) -->
There is one example repository per standardized device profile in ASHRAE 135-2024 Annex L. An example marked ⛔ is blocked: the stack cannot yet perform that profile's function through its public API, and the example's README says what it does today. Pick the profile your device claims, then the language you build in. "Ask" means the example hasn't been built yet for that language - [contact Chipkin](https://store.chipkin.com/contact-us) if you need one.

### Controllers (Annex L.4)

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-SS**](https://bacnetstack.com/documentation/profiles/b-ss/) Smart Sensor | [B-SS-CPP](https://github.com/chipkin/BACnetProfileExample-B-SS-CPP) | [B-SS-Node](https://github.com/chipkin/BACnetProfileExample-B-SS-Node) | [B-SS-CS](https://github.com/chipkin/BACnetProfileExample-B-SS-CS) | [B-SS-Rust](https://github.com/chipkin/BACnetProfileExample-B-SS-Rust) | [B-SS-Python](https://github.com/chipkin/BACnetProfileExample-B-SS-Python) | [B-SS-Go](https://github.com/chipkin/BACnetProfileExample-B-SS-Go) |
| [**B-SA**](https://bacnetstack.com/documentation/profiles/b-sa/) Smart Actuator | [B-SA-CPP](https://github.com/chipkin/BACnetProfileExample-B-SA-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-ASC**](https://bacnetstack.com/documentation/profiles/b-asc/) Application Specific Controller | [B-ASC-CPP](https://github.com/chipkin/BACnetProfileExample-B-ASC-CPP) | [B-ASC-Node](https://github.com/chipkin/BACnetProfileExample-B-ASC-Node) | [B-ASC-CS](https://github.com/chipkin/BACnetProfileExample-B-ASC-CS) | Ask | [B-ASC-Python](https://github.com/chipkin/BACnetProfileExample-B-ASC-Python) | Ask |
| [**B-AAC**](https://bacnetstack.com/documentation/profiles/b-aac/) Advanced Application Controller | [B-AAC-CPP](https://github.com/chipkin/BACnetProfileExample-B-AAC-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-BC**](https://bacnetstack.com/documentation/profiles/b-bc/) Building Controller | [B-BC-CPP](https://github.com/chipkin/BACnetProfileExample-B-BC-CPP) | Ask | [B-BC-CS](https://github.com/chipkin/BACnetProfileExample-B-BC-CS) | Ask | [B-BC-Python](https://github.com/chipkin/BACnetProfileExample-B-BC-Python) | Ask |

### Life safety controllers (Annex L.5)

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-LSC**](https://bacnetstack.com/documentation/profiles/b-lsc/) Life Safety Controller | [B-LSC-CPP](https://github.com/chipkin/BACnetProfileExample-B-LSC-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-ALSC**](https://bacnetstack.com/documentation/profiles/b-alsc/) Advanced Life Safety Controller | [B-ALSC-CPP](https://github.com/chipkin/BACnetProfileExample-B-ALSC-CPP) | Ask | Ask | Ask | Ask | Ask |

### Access control controllers (Annex L.6)

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-ACC**](https://bacnetstack.com/documentation/profiles/b-acc/) Access Control Controller | [B-ACC-CPP](https://github.com/chipkin/BACnetProfileExample-B-ACC-CPP) ⛔ blocked on stack #2150, #2044 | Ask | Ask | Ask | Ask | Ask |
| [**B-AACC**](https://bacnetstack.com/documentation/profiles/b-aacc/) Advanced Access Control Controller | [B-AACC-CPP](https://github.com/chipkin/BACnetProfileExample-B-AACC-CPP) ⛔ blocked on stack #2150, #2044 | Ask | Ask | Ask | Ask | Ask |

### Lighting controllers (Annex L.11)

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-LD**](https://bacnetstack.com/documentation/profiles/b-ld/) Lighting Device | [B-LD-CPP](https://github.com/chipkin/BACnetProfileExample-B-LD-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-LS**](https://bacnetstack.com/documentation/profiles/b-ls/) Lighting Supervisor | [B-LS-CPP](https://github.com/chipkin/BACnetProfileExample-B-LS-CPP) | Ask | Ask | Ask | Ask | Ask |

### Elevator controllers (Annex L.13)

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-EM**](https://bacnetstack.com/documentation/profiles/b-em/) Elevator Monitor | [B-EM-CPP](https://github.com/chipkin/BACnetProfileExample-B-EM-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-EC**](https://bacnetstack.com/documentation/profiles/b-ec/) Elevator Controller | [B-EC-CPP](https://github.com/chipkin/BACnetProfileExample-B-EC-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-AEC**](https://bacnetstack.com/documentation/profiles/b-aec/) Advanced Elevator Controller | [B-AEC-CPP](https://github.com/chipkin/BACnetProfileExample-B-AEC-CPP) | Ask | Ask | Ask | Ask | Ask |

### Authentication and authorization (Annex L.14)

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-AS**](https://bacnetstack.com/documentation/profiles/b-as/) Authorization Server | [B-AS-CPP](https://github.com/chipkin/BACnetProfileExample-B-AS-CPP) ⛔ blocked on stack #2043 | Ask | Ask | Ask | Ask | Ask |

### Miscellaneous (Annex L.7, combinable with any one family)

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-BBMD**](https://bacnetstack.com/documentation/profiles/b-bbmd/) Broadcast Management Device | [B-BBMD-CPP](https://github.com/chipkin/BACnetProfileExample-B-BBMD-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-ACDC**](https://bacnetstack.com/documentation/profiles/b-acdc/) Access Control Door Controller | [B-ACDC-CPP](https://github.com/chipkin/BACnetProfileExample-B-ACDC-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-ACCR**](https://bacnetstack.com/documentation/profiles/b-accr/) Access Control Credential Reader | [B-ACCR-CPP](https://github.com/chipkin/BACnetProfileExample-B-ACCR-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-RTR**](https://bacnetstack.com/documentation/profiles/b-rtr/) Router | [B-RTR-CPP](https://github.com/chipkin/BACnetProfileExample-B-RTR-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-GW**](https://bacnetstack.com/documentation/profiles/b-gw/) Gateway | [B-GW-CPP](https://github.com/chipkin/BACnetProfileExample-B-GW-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-DAP**](https://bacnetstack.com/documentation/profiles/b-dap/) Device Address Proxy | [B-DAP-CPP](https://github.com/chipkin/BACnetProfileExample-B-DAP-CPP) ⛔ blocked on stack #2032 | Ask | Ask | Ask | Ask | Ask |
| [**B-SCHUB**](https://bacnetstack.com/documentation/profiles/b-schub/) BACnet/SC Hub | [B-SCHUB-CPP](https://github.com/chipkin/BACnetProfileExample-B-SCHUB-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-GENERAL**](https://bacnetstack.com/documentation/profiles/b-general/) General device (Annex L.8) | *(satisfied by every example above)* | — | — | — | — | — |

### Operator interfaces and workstations (Annex L.1–L.3, L.9–L.10, L.12)

Client-side profiles.

| Profile | C++ | Node.js | C# | Rust | Python | Go |
|---|---|---|---|---|---|---|
| [**B-OD**](https://bacnetstack.com/documentation/profiles/b-od/) Operator Display | [B-OD-CPP](https://github.com/chipkin/BACnetProfileExample-B-OD-CPP) | Ask | Ask | Ask | Ask | Ask |
| [**B-OWS**](https://bacnetstack.com/documentation/profiles/b-ows/) Operator Workstation | planned | — | — | — | — | — |
| [**B-AWS**](https://bacnetstack.com/documentation/profiles/b-aws/) Advanced Operator Workstation | planned | — | — | — | — | — |
| [**B-XAWS**](https://bacnetstack.com/documentation/profiles/b-xaws/) Extended Advanced Operator Workstation | planned | — | — | — | — | — |
| [**B-LSAP**](https://bacnetstack.com/documentation/profiles/b-lsap/) Life Safety Annunciator Panel | planned | — | — | — | — | — |
| [**B-LSWS**](https://bacnetstack.com/documentation/profiles/b-lsws/) Life Safety Workstation | planned | — | — | — | — | — |
| [**B-ALSWS**](https://bacnetstack.com/documentation/profiles/b-alsws/) Advanced Life Safety Workstation | planned | — | — | — | — | — |
| [**B-ACSD**](https://bacnetstack.com/documentation/profiles/b-acsd/) Access Control Security Display | planned | — | — | — | — | — |
| [**B-ACWS**](https://bacnetstack.com/documentation/profiles/b-acws/) Access Control Workstation | planned | — | — | — | — | — |
| [**B-AACWS**](https://bacnetstack.com/documentation/profiles/b-aacws/) Advanced Access Control Workstation | planned | — | — | — | — | — |
| [**B-LOD**](https://bacnetstack.com/documentation/profiles/b-lod/) Lighting Operator Display | planned | — | — | — | — | — |
| [**B-ALWS**](https://bacnetstack.com/documentation/profiles/b-alws/) Advanced Lighting Workstation | planned | — | — | — | — | — |
| [**B-LCS**](https://bacnetstack.com/documentation/profiles/b-lcs/) Lighting Control Station | planned | — | — | — | — | — |
| [**B-ALCS**](https://bacnetstack.com/documentation/profiles/b-alcs/) Advanced Lighting Control Station | planned | — | — | — | — | — |
| [**B-ED**](https://bacnetstack.com/documentation/profiles/b-ed/) Elevator Display | planned | — | — | — | — | — |
| [**B-EWS**](https://bacnetstack.com/documentation/profiles/b-ews/) Elevator Workstation | planned | — | — | — | — | — |
| [**B-AEWS**](https://bacnetstack.com/documentation/profiles/b-aews/) Advanced Elevator Workstation | planned | — | — | — | — | — |

⛔ = Blocked Example (blocked on the named stack gap). "Ask" = not yet built for that language; contact Chipkin if you need it. Profile definitions: ANSI/ASHRAE 135-2024 Annex L, and each profile's page on <https://bacnetstack.com/profiles/>. BIBB definitions: Annex K. Get the stack: <https://store.chipkin.com/services/stacks/bacnet-stack>.
<!-- PROFILE-TABLE:END -->

## References

- **ANSI/ASHRAE Standard 135** (BACnet) - the protocol standard. Object
  model (Clause 12), alarm and event services (Clause 13), services (Clause
  16), BACnet/IP (Annex J), device profiles (Annex L). Purchase / preview via
  the [ASHRAE store](https://www.ashrae.org/technical-resources/standards-and-guidelines).
- **What is BACnet?** - the BACnet primer:
  <https://bacnetstack.com/documentation/getting-started/bacnet-primer/>.
- **CAS BACnet Stack documentation** - <https://bacnetstack.com/documentation/>.
- **CAS BACnet Stack** - product page:
  <https://store.chipkin.com/services/stacks/bacnet-stack>.
- **CAS BACnet Explorer** - client for testing this device:
  <https://store.chipkin.com/products/tools/cas-bacnet-explorer>.
- **B-ALSC example** (the Advanced Life Safety Controller: this device plus an
  Event Log, scheduling and a recipient list another device may change) -
  <https://github.com/chipkin/BACnetProfileExample-B-ALSC-CPP>.
- **Shared helper used by this example** - [`common/README.md`](common/README.md).

See also [TUTORIAL.md](TUTORIAL.md), [docs/PICS.md](docs/PICS.md),
[TODO.md](TODO.md) and [CHANGELOG.md](CHANGELOG.md).
