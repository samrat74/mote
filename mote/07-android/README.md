# Mote Remote (Android app)

**Planned software. Compiles, not tested on a phone.**

The app shows the song from your phone (Spotify or any player) on Mote. Mote keys and wheel
control the phone: play/pause, next, previous, volume. It uses Bluetooth LE and the GATT service in
`../03-firmware/docs/ble-remote.md` (protocol version 1). The app holds no Spotify login.

## What you need
- Android 8.0 or newer (API 26).
- Android Studio (latest). The cloud computer could not build the APK (see STATUS.md).
- A Mote or a DevKitC with the BLE remote firmware, and "Phone remote" turned on in Settings.

## Build and install
1. Open the folder `07-android` in Android Studio. Let Gradle sync. Android Studio installs the SDK.
2. Connect the phone with USB. Turn on Developer options and USB debugging.
3. Press Run. Or from a terminal: `./gradlew :app:assembleDebug` then install
   `app/build/outputs/apk/debug/app-debug.apk` with `adb install -r`.

(`gradlew` uses Gradle 8.10.2 and needs Java 17 or newer.)

## First use
1. Open "Mote Remote". Press **1. Allow Bluetooth** and accept.
2. Press **2. Allow notification access**. Find "Mote Remote" in the list and turn it on.
   Android needs this to let an app read media sessions. The app reads no notifications.
3. On Mote: Settings, "Phone remote" on. Mote advertises for 60 seconds.
4. Press **3. Start**. The phone finds Mote and shows a 6-digit number. Mote shows 6 digits.
   If the numbers are the same, press yes on both. This is done only once.
5. Link shows READY. Play a song in Spotify. The title shows on Mote.

Later: press Start (or keep the service on). Turn on "Phone remote" on Mote. The phone connects
by itself. If battery saver stops the app, set the app battery use to "Unrestricted".

## Problems
- "Notification access: NO": do step 2 again.
- Link stays CONNECTING: Mote is not advertising. Turn "Phone remote" off and on.
- Pairing fails after a Mote reset: press **Forget Mote** in the app, and remove "Mote" in the
  phone Bluetooth settings. Then do step 3 again.
- WRONG_VERSION: Mote firmware has a newer protocol. Update the app.

## Code map
| File | Job |
|---|---|
| `protocol/.../MoteProtocol.kt` | UUIDs, frame encode/decode (pure Kotlin, unit tested) |
| `app/.../MoteLink.kt` | BLE central: scan, bond, version check, subscribe, write queue |
| `app/.../MediaBridge.kt` | Reads the active MediaSession, sends Now Playing, runs commands and volume |
| `app/.../RemoteService.kt` | Foreground service, keeps the link when the screen is off |
| `app/.../MainActivity.kt` | One screen: permissions, start, stop, status |
| `app/.../MediaListener.kt` | Empty NotificationListenerService (the key for media sessions) |

## Tests
`gradle -c settings-protocol-only.gradle.kts :protocol:test` runs 14 unit tests with no Android SDK.
They check the UUIDs, the 0x1F-joined Now Playing frame (244-byte limit, UTF-8 cut, bad frames),
the Clock frame (little-endian), Volume and Command frames, and the version check.

## Decisions made overnight (Samrat can change any of these)
- Plain Android views, no AndroidX or Compose: fewer libraries, less to break.
- Pairing: the app calls `createBond()` itself, so Android shows the numeric comparison.
- Reconnect: `autoConnect=true` to the saved address (Mote advertises only 60 s per start).
- Now Playing writes use "write without response"; only the newest frame is sent (old ones dropped).
- Position is sent on each change and every 10 s while playing (as in the spec).
- Volume: phone to Mote on each change (0-100); Mote to phone on notify. Commands 4/5 change the phone volume by one step.
- Command 6 (like) is ignored for now.
- Title is cut to 100 bytes, artist to 70, album to the rest of the 244 bytes.
- The app ignores unknown command codes (a newer Mote can add codes).
