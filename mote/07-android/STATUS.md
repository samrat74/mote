# 07-android STATUS (P7 / package D)

Updated 11 Dec 2026. **Planned software. Compiles, not tested on a phone.**

## Done
- `protocol/`: pure Kotlin module for the GATT frames. 14 unit tests, all pass (gradle, JDK 21).
- `app/`: Kotlin app: MediaSession bridge (Spotify included), BLE central with pairing, version
  check, notify subscribe, Clock write, Now Playing and Volume writes, foreground service, one screen.
- Compile check: all Kotlin sources (app + protocol) compile with kotlinc 2.0.21 against the
  Android 15 class library (Robolectric android-all). 0 errors.
- README with install steps for Samrat.

## Not done / open
- **No APK.** The cloud proxy blocks `dl.google.com`, so the Android SDK and the Android Gradle
  Plugin (Google Maven) can not be fetched. `app/build.gradle.kts` (AGP 8.7.3) is not built here.
  Possible faults: Gradle/AGP sync settings. Fix on the PC with Android Studio.
- Not tested on a phone or with a real Mote. BLE pairing and the foreground service on Android 14/15
  are the most likely places for faults. Test against the DevKitC firmware (A3).
- No instrumented tests, no icon, no release signing.
- Like command (6) is not used.
- Spotify Web API route (R6.4) not built (spec says "not in scope").

## Spec check
`03-firmware/docs/ble-remote.md` read again at the end (see git log for the checked version).
UUIDs, properties, 0x1F field order, Clock layout and Command codes match.
