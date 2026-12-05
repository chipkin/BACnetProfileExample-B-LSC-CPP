# Tutorial - extending and reviewing the B-LSC example

[README.md](README.md) says what this example *is*. This document is the
*how*: how to extend it into your own device, who serves which property, how
to review the result for conformance, and what goes wrong when you get it
subtly right.

Read this once before you start changing `main.cpp`. The most expensive
mistake in this example is silent, and the section it lives in is
[Adding an object](#adding-an-object---read-this-first).

- [Extending the example](#extending-the-example)
- [Who serves what: the application or the stack?](#who-serves-what-the-application-or-the-stack)
- [Adding an object - read this first](#adding-an-object---read-this-first)
- [Reviewing your device](#reviewing-your-device)
- [Troubleshooting](#troubleshooting)

## Extending the example

The example is intentionally linear so it's easy to change.

**Change a sensor's value or name** - edit the constants / callbacks in
`main.cpp` (e.g. `g_analogInput1Value`, or the colour-name strings in
`GetPropertyCharString`).

**Change the device identity before you ship** - vendor ID, vendor name,
model name, description, firmware revision and device name are
all in the `CHANGE ALL OF THIS BEFORE YOU SHIP` block at the top of
`main.cpp`, with a per-field comment saying what to change it to and why.
That block is the authoritative checklist; it is in the source rather than
here so it cannot be skipped by someone who only reads the code. The full
checklist for a new device is on bacnetstack.com:
[New-device checklist](https://bacnetstack.com/documentation/getting-started/new-device-checklist/). In
particular, `DEVICE_NAME` carries its own warning: `Object_Name` must be
unique across the BACnet internetwork. The name there is only the default:
each unit takes its own with `--deviceName` at start-up, as it takes its
instance with `--deviceID`, and its DeviceCommunicationControl /
ReinitializeDevice password with `--dcc-password`. A real product configures
it per unit (a serial
number, DIP switches, a config file, or this argument); shipping two units
with the same `Object_Name` is a spec violation clients will not politely
ignore.

**Wire in a real detector** - the smoke detector is simulated (`main.cpp`
section 3). Everything it does goes through one function,
`ApplyDetectorReading(reading)`: call it with `LIFE_SAFETY_STATE_QUIET`,
`_ALARM` or `_FAULT` whenever your detector loop reports a change, from the
main loop (it calls `BACnetStack_UpdateValue`, which must run on the stack's
thread). Then delete `simulation/`, the `SimulationControl::` calls in
`main()`, `HandleSimulationCommand()` and `SIMULATION_SOURCES` in
`CMakeLists.txt`.

**Change who gets the alarms** - Notification Class 1 names its one recipient
by device instance, `RECIPIENT_DEVICE_INSTANCE` (389107). Set it to your
head-end's instance; the stack finds the address from its I-Am (and sends a
Who-Is for it until it has one). A recipient that has not announced itself
gets nothing - check the Device's `Device_Address_Binding` if alarms vanish.
That entry is the default: `Recipient_List` is writable, so a management
station can redirect the alarms at run time (a written list lasts until the
example restarts). A B-LSC is "not required to support modification of its
alarm and event reporting by another device" (L.5.2), but a read-only
`Recipient_List` would have to be the one unconfirmed local-broadcast entry
clause 12.21 defines, which would lose the confirmed delivery to a named
workstation.

**Change the latching and reset rules** - they are the "logic internal to the
device" cl. 12.15 leaves a local matter, in `main.cpp` sections 2 and 9: `FollowReading()`
(what latches), `OperationFits()` (which LifeSafetyOperation is valid in
which state - return false and the stack answers `OBJECT` /
`INVALID_OPERATION_IN_THIS_STATE`), `ApplyOperation()` (what it does) and
`OperationExpectedOf()`. The stack checks only that a named object exists;
whether an operation fits the object's state is entirely the callback's call.

## Who serves what: the application or the stack?

The single most common question when reading `main.cpp` is "who answers this
property?" For Life Safety Point 1 **"Amber"** - the alarm-capable object,
and the most interesting one in this example:

| Property | Served by | How |
|---|---|---|
| `Object_Identifier` | **stack** | generated from the object you added |
| `Object_Type` | **stack** | generated |
| `Object_List` | **stack** | generated (Device object) |
| `Property_List` | **stack** | generated |
| `Status_Flags` | **stack** | generated (and reflects the alarm state) |
| `Event_State` | **stack, genuinely computed** | because this example arms an intrinsic ChangeOfLifeSafety algorithm plus a fault algorithm on Amber (`SetIntrinsicChangeOfLifeSafetyAlgorithm`/`SetFaultLifeSafetyAlgorithm` + `SetAlarmsAndEventsForObjectEnabled`), the stack drives `Event_State` to `normal` / `life-safety-alarm` / `fault`. On an object with no alarming configured, nothing serves `Event_State` and it reads its datatype default `normal(0)` by coincidence - the opposite situation, and the one every other input/output object in this file is in. |
| `Present_Value` / `Tracking_Value` | **you** | `GetPropertyEnumerated`, from `LifeSafetyObjectState` (moved by the detector and `LifeSafetyOperation()`; read-only on the wire) |
| `Mode` | **you** | `GetPropertyEnumerated` / `SetPropertyEnumerated` |
| `Reliability` | **stack**, from two stages | your callback serves the *first* stage (cl. 13.2.2.2: the hardware's own health - always `no-fault-detected` here); the stack's `FAULT_LIFE_SAFETY` algorithm supplies the *second* (`multi-state-fault` while `Present_Value` is `fault`) and serves the combination. Do not compute the algorithm's answer in the callback: the stack does not use it. |
| `Silenced` | **you** | `GetPropertyEnumerated`, updated by `LifeSafetyOperation()` |
| `Operation_Expected` | **you** | `GetPropertyEnumerated` |
| `Object_Name` | **you** | `GetPropertyCharString` |

That `Event_State` row is the whole point of B-LSC: arming the algorithm is
what turns a plain Life Safety Point into an alarm source, and it is
why `Event_State` moves from "defaulted by coincidence" to "genuinely
computed" the moment you copy this pattern to a new alarming object.

The stack passes every Life Safety Point/Zone property to this file's
callbacks, so a client sees what this table describes: every row reads over
the wire.

For every other object type in this example (Analog/Binary/Multi-State Input,
the three commandable Outputs, Notification Class, Network Port), the
callbacks above work end to end today - see
[docs/PICS.md](docs/PICS.md#11-objects-and-properties) for the full,
generated per-object breakdown.

The Network Port is the object people most often get wrong: the stack cannot
know the host's IP address, so the port reports only the addressing your
callbacks serve - `IP_Address` and `IP_Subnet_Mask` (Octet String, 4 octets)
and `BACnet_IP_UDP_Port` - and the stack builds the port's `MAC_Address` from
`IP_Address` and `BACnet_IP_UDP_Port`. See
[Network Port](https://bacnetstack.com/documentation/data-links/bacnet-ip/network-port/)
on bacnetstack.com.

## Adding an object - read this first

Adding an object is the easiest place to ship a silent non-conformance. The
callbacks are **not uniformly strict**: `GetPropertyReal` /
`GetPropertyEnumerated` / `GetPropertyUnsignedInteger` match on object type
**and instance** (directly, or through `GetCommandable()`, which looks up the
exact type+instance pair) - so a new instance falls through every one of
them. `GetPropertyBool` is the exception: it serves `Out_Of_Service` on
object **type only**, so a new instance gets it for free.

Here is the part that matters, and it is the opposite of what most people
assume: falling through a callback does **not** reliably produce an error.
The stack errors only for a short list of properties it refuses to invent -
`Present_Value`, `Number_Of_States`, `Relinquish_Default`, `Local_Date` and
`Local_Time`. (A Network Port's `APDU_Length` is generated by the stack for
this device's BACnet/IP port, so it is never asked for.) For **everything
else** it **silently substitutes a default**, while `Property_List` still
advertises the property as present:

| Property | If you forget to serve it | Loud? |
|---|---|:--:|
| `Present_Value` | Error (`read-access-denied`) | yes |
| `Object_Name` | reads back as a made-up **`"Object <type>,<instance>"`**, e.g. `"Object 0,2"` | **no** |
| `Units` | reads back as **`no-units` (95)** | **no** |
| `Out_Of_Service` | served on type alone - works by accident | n/a |

**Doesn't the `errorCode` out-parameter fix this?** Only if you use it, and
only where it is right to. Each `GetProperty*` callback ends with a
`uint32_t* errorCode` that the stack presets to `success` and reads only when
you return `false`, so you *can* turn any decline into a chosen BACnet error.
But ending every callback with `*errorCode = unknown-property` breaks the
device: the stack's decline-and-fabricate path is what answers required
properties an application is not expected to serve - the Device's
`Max_APDU_Length_Accepted`, `APDU_Timeout` and `Number_Of_APDU_Retries` among
them. Name an error on the catch-all and those start failing instead of
answering. Set `errorCode` only where *this device* knows the read is wrong;
`main.cpp` does it in exactly one place, `State_Text` with an out-of-range
array index.

So a half-added object does not look broken; it looks **healthy**: a
placeholder name and the wrong units, which every scan tool renders as a
perfectly good object. (Older stacks made up the name `"undefined"` for every
such object, so two of them in one device even shared a name, a BTL failure.)
**"It scanned OK" is exactly the failure mode, not evidence against it.**

When you add an instance:

1. Add its instance constant. Naming: a second object of a type is
   `"<Colour> 2"` - each object *type* owns one colour series-wide.
2. `BACnetStack_AddObject` it in `AddSensorOutputAndLifeSafetyObjects()`,
   checking the return like every other stack call in this file.
3. Serve **every** required property in the relevant `Get*`/`Set*` callbacks.
4. If it should alarm, arm it: `SetAlarmsAndEventsForObjectEnabled` +
   `SetIntrinsicChangeOfLifeSafetyAlgorithm`/`SetFaultLifeSafetyAlgorithm`,
   and wire it to a Notification Class (`AddNotificationClassObject` +
   `AddRecipientToNotificationClass`, or reuse an existing one).
5. If it is commandable, enable `Priority_Array` and `Relinquish_Default` and
   make `Present_Value` writable - see `MakeOutputsCommandable()` and
   its comment on why this is a no-op for the built-in Output types but
   load-bearing for a Value type.
6. Read back **every** required property of the new object with a BACnet
   client and **diff it against an existing object of the same type**. Any
   property that comes back as an `"Object <type>,<instance>"` placeholder
   name, `no-units`, or `0` where the
   existing object returns something real is a step you missed. Because the
   failure is silent (see the table above), this diff is the only thing that
   catches it.

## Reviewing your device

After you have changed anything, review it against the conformance statement
rather than against "it looked fine in the explorer":

1. Regenerate [docs/PICS.md](docs/PICS.md) after editing `docs/objects.json`
   (see [Keeping the PICS honest](#keeping-the-pics-honest) below).
2. Read **every** property listed for **every** object with a BACnet client,
   and compare the value against the PICS. An `"Object <type>,<instance>"`
   placeholder name, `no-units` and `0` are the three shapes a missed callback takes. `tests/run_wire_tests.py`
   reads every listed property and fails on any that does not return a
   value - keep it passing, then check the values yourself.
3. Diff a new object of a type against the existing one of that type.
   Anything that differs and shouldn't is a callback that matched on
   instance.
4. Run the Wire Tests: `tests/life_safety_test.py` and `tests/fault_test.py`
   play the whole scenario (smoke, alarm to the workstation, silence,
   acknowledge, reset, a detector fault) and each way it fails. If you changed
   a rule, change its test, and check the test fails without your change
   (mutation-verify it - `tests/README.md`).
5. WriteProperty a commandable output's `Present_Value` at a priority,
   re-read it (and its `Priority_Array`), then write `NULL` to relinquish and
   confirm it falls back to `Relinquish_Default`. Confirm a write to a
   read-only input is rejected.
6. SubscribeCOV to Bronze's or Amber's `Present_Value`; change it (up/down
   key for Bronze, `detector smoke` on the test control channel for Amber) and
   confirm a COV notification arrives.
7. ReinitializeDevice `COLDSTART`; confirm a `SimpleACK`, then that the
   process actually restarts and re-announces with an I-Am.

### Keeping the PICS honest

`docs/PICS.md` is partly generated. `docs/objects.json` describes each object
and who serves which property; a tool in the example-series repository
regenerates the object tables from it and the stack's own property data:

```bash
python tools/gen-objects-properties.py BACnetProfileExample-B-LSC-CPP            # rewrite
python tools/gen-objects-properties.py BACnetProfileExample-B-LSC-CPP --check    # fail if stale
```

(That tool lives in the example-series repository, not in this one. If you
only have this repository, edit the generated block by hand and keep it
matching the callbacks in `main.cpp`.)

When you add an object or a property to `main.cpp`, update `docs/objects.json`
in the same change and regenerate. The `app` list is what the callbacks
serve; `accepted` is for a required property you deliberately leave to the
stack's default, and each one needs a justification. Anything required, not
in `app` and not in `accepted`, comes out as a ⚠ row in the generated table -
that is a defect the generator can catch, and a different thing from the
Life Safety Point/Zone wire-level defect this document keeps calling out
separately (the generator has no way to see that; it only knows a callback
exists in the source).

## Troubleshooting

| Symptom | Cause / fix |
|---------|-------------|
| ReadProperty of Amber's/Azure's `Object_Name`, `Present_Value`, or almost anything but `Object_Identifier`/`Object_Type` returns `Error(...): object: unknown-object` | Your stack is older than this example needs. Update the stack submodule to the version README "Versions" names. |
| The example stops at start-up with `Error: Failed to enable the LifeSafetyOperation (AE-LS-B) ...` | The stack was built without `STACK_OPTION_DM_LSO_LIFE_SAFETY_OPERATION`. The stack's default build, the `STACK_OPTION_PROFILE_B_LSC` preset and `CMakeLists.txt` all define it; a STATIC/DLL library must be built with one of them - README "Build". |
| The example stops at start-up with `Error: Failed to enable the ReinitializeDevice (DM-RD-B, beyond B-LSC) ...` (or a TimeSynchronization line) | The stack was built with the `STACK_OPTION_PROFILE_B_LSC` preset, which leaves out the services this example offers beyond B-LSC. Add `STACK_OPTION_DM_RD_REINITIALIZE_DEVICE` and `STACK_OPTION_TIME_SYNCHRONIZATION`, or delete those services from `EnableServices()` - README "Build". |
| No alarm reaches the workstation | It has not announced itself: Notification Class 1 names it by device instance (389107), and the stack can only send to an instance it has bound. Read the Device's `Device_Address_Binding`; make the workstation send an I-Am (or answer the stack's Who-Is). |
| A RESET gets `Error(object, invalid-operation-in-this-state)` | By design: the detector still sees smoke, or nothing is latched. Clear the smoke first (`detector quiet`). |
| On start-up the app prints a wall of red `Error:` lines but the device works | **Expected - this is not your bug.** Two benign sources, both from the stack's own debug logging: (1) the device receives its **own** broadcast I-Am and logs a decode cascade - any BACnet/IP device that listens for broadcasts hears itself; (2) a one-time *"UUID has not been set. A UUID must be set for the BACnetSC device to start."* - the stack starts a BACnet/SC datalink these IP-only examples never configure. |
| CMake error: *"CAS BACnet Stack adapter not found under: ..."* | Submodules not initialized. Run `git submodule update --init --recursive` (or pass `-D CAS_STACK_DIR=...`). |
| `CASBACnetStackDLL.h: No such file or directory` | Same - submodules not checked out. |
| Windows: *"No CMAKE_CXX_COMPILER could be found"* | Install Visual Studio with the "Desktop development with C++" workload, then re-run from a fresh terminal. |
| First build seems stuck for minutes | Normal - it's compiling ~600 stack files. Only the first build is slow. |
| App prints *"Failed to bind UDP port 47808"* | Another BACnet program is already using 47808. Stop it, or run with `--port <n>`. |
| Client sends Who-Is but sees no I-Am | Firewall is blocking UDP 47808, or the client and device are on different subnets (Who-Is is a broadcast). Allow the port; test on the same subnet first. |
| Replies show an unexpected device instance or vendor | Another BACnet device is already answering on this host/port. Stop the other device, or use `--port`. |
