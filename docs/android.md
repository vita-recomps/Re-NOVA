# Android arm64

See [INSTALLING](INSTALLING.md#android) for the player quick-start and
[BUILDING](BUILDING.md) for the overall build and release process.

Re:NOVA targets Android 9 or later on 64-bit ARM with Vulkan 1.1.
The standalone APK includes the frontend and the tools to compile the
player's own PCSG00351 1.05 installation on the device. It contains no
game, firmware, native game modules or translation. The optional English
patch and movie archive are available from [Arks-Layer](https://arks-layer.com/nova.html).

## First launch

1. Copy your game and update to the device. A combined ZIP with
   `app/PCSG00351/` and `patch/PCSG00351/` at the root worked on Thor.
   If setup reports an invalid header, try repacking the same files
   as a classic ZIP without ZIP64, provided they fit. Two ZIP64 copies
   failed in testing. Keep your original dump.
2. Install the APK, open Re:NOVA and choose the ZIP in the system file
   picker. With an internet connection, setup can fetch the missing
   firmware from Sony. The system GPU driver worked on Thor.
3. Keep the device charging while setup builds nine native modules.
   The build runs locally. Leave the installed files on the device.

To install DLC or mods during play, save first and open **Settings → Game →
Manage add-ons**. Confirm to exit to setup or cancel to keep playing.

For English, select **English translation** in setup after the build.
Choose **English patch** and, optionally, **Subtitled cutscenes** to install
each download directly from Arks-Layer. Long-press the Re:NOVA icon and
choose **Add an add-on** to reopen setup later. For a local install, put
the patch and optional movie CPKs under `rePatch/PCSG00351/` in a ZIP and
select it with **Add an add-on or mod…**. Select **Play** when installation
finishes. Changing these files does not require another native build.

Back up your saves before upgrading. Install the new signed APK over
the current release. Uninstalling first can erase the game's data.
The debug and release apps have separate data folders.

## Developer build

Use a recursive checkout with the pinned Vita3K and vita-recomp-kit
submodules. For the native build use Linux with CMake, Ninja, a host
C++ compiler and Android NDK r29. Packaging uses Python 3.12, JDK 21,
Android SDK platform 35, build tools 35 and the fork's Gradle wrapper.
Set `ANDROID_HOME` and `JAVA_HOME` for the SDK and JDK.

```sh
python3 -I tools/build-android.py --ndk "$ANDROID_HOME/ndk/29.0.14206865"
adb install -r build/android/re-nova-debug.apk
```

The debug package is `io.github.vitarecomps.renova.debug`. Its saves
and settings are separate from the release package
`io.github.vitarecomps.renova`. Use `--package io.github.vitarecomps.renova.debug`
with the kit's `android.py push` when targeting a debug install.

For a split build, first build the native target on Linux.

```sh
cmake -S third_party/vita3k -B build/android/native -G Ninja \
  -DPython3_EXECUTABLE="$(command -v python3.12)" \
  -DCMAKE_TOOLCHAIN_FILE="$NDK/build/cmake/android.toolchain.cmake" \
  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=28 -DCMAKE_BUILD_TYPE=RelWithDebInfo \
  -DVITA3K_GAMES_ONLY=ON -DUSE_DISCORD_RICH_PRESENCE=OFF
cmake --build build/android/native --target re-nova -j4
```

Pass `--native-bin` pointing to the resulting `bin` folder on the
packaging host. It must contain `libre-nova.so` and the four driver
hook libraries. Use the same source revision on both hosts.
The kit downloads the pinned build tools into `build/android/downloads`.
Use `--tools` only to reuse the same checkout's prepared toolchain.
Regenerate it whenever the kit, build inputs or toolchain lock changes.

For a signed build add `--release --version <version> --code <integer>`
and set the Gradle signing environment (`ANDROID_KEYSTORE`,
`ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS` and optionally
`ANDROID_KEY_PASSWORD`). Increase the version code for each release.
Verify signing and test an upgrade before distribution.
