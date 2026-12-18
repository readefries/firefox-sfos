# Hardware volume keys do not affect Firefox audio

## Root cause

Cubeb's PulseAudio backend (`third_party/rust/cubeb-pulse/src/backend/stream.rs`) creates every playback
stream with `module-stream-restore.id = "cubeb-output-v1:<app name>"` (here `cubeb-output-v1:Nightly`).

Sailfish's volume rocker goes lipstick -> `com.Meego.MainVolume2` (`module-meego-mainvolume`, on the
PulseAudio D-Bus socket `/run/user/100000/pulse/dbus-socket`) -> `module-stream-restore-nemo`
(`route_table=/etc/pulse/x-maemo-route.table`). That module applies the step volume to sink inputs through the
role-keyed entry `sink-input-by-media-role:x-maemo`. Sailfish's `module-match` gives all streams
`media.role = x-maemo`, so normal apps (Qt, GStreamer, Moira) get restore id
`sink-input-by-media-role:x-maemo` and follow the rocker. A stream with a custom restore id is keyed on that
entry instead and is never touched: Firefox's sink input stays at 100% whatever the step is.

Firefox is otherwise fine: backend is PulseAudio, `media.role = x-maemo` is set by Sailfish, policy group is
`othermedia` (route_audio, limit_volume, cork_stream; same flags as `player`), so routing/corking work.

## Observations (phone, 2026-12-17)

```
$ pactl list sink-inputs        # production firefox-sfos vs Moira (a normal app), main volume step 2
Sink Input #125  Volume: 29%   application.process.binary = "harbour-moira"
    policy.group = "player"  module-stream-restore.id = "sink-input-by-media-role:x-maemo"
Sink Input #225  Volume: 100%  application.process.binary = "firefox"
    policy.group = "othermedia"  module-stream-restore.id = "cubeb-output-v1:Nightly"  media.role = "x-maemo"
```

Controlled reproduction without root, stepping the main volume over D-Bus
(`dbus-send --address=unix:path=/run/user/100000/pulse/dbus-socket --dest=org.PulseAudio.Core1
/com/meego/mainvolume2 org.freedesktop.DBus.Properties.Set string:com.Meego.MainVolume2 string:CurrentStep variant:uint32:N`)
with two `pacat` streams, one default and one with `PULSE_PROP="module-stream-restore.id=cubeb-output-v1:TestApp"`:

| MainVolume step | default stream (role key) | `cubeb-output-v1:` stream |
|---|---|---|
| 2  | 29%  | 100% |
| 6  | 60%  | 100% |
| 2  | 29%  | 100% |

The same offset applies to the already existing Firefox stream (#225 stayed 100% across steps).

Could not drive a real Firefox playback in the test package (headless-ish: `~/ffsfos-clipfix` firefox opened
no PulseAudio stream for a data: page with an AudioContext, even with autoplay prefs relaxed; the display kept
blanking), so the Firefox side is confirmed from the existing production stream's properties and
the pacat equivalent, not from a live rocker press.

## Fix

* `patches/firefox/0009-cubeb-pulse-optional-no-restore-id.patch`: cubeb-pulse skips the custom restore id when
  `CUBEB_PULSE_NO_STREAM_RESTORE_ID` is set (also updates the crate's `.cargo-checksum.json`).
* `rpm/launcher.c` sets that variable, so streams fall back to `sink-input-by-media-role:x-maemo`.

Side effect: Firefox's remembered volume is then shared with all other `x-maemo` streams, which is the
Sailfish convention.

Alternative without a Gecko patch: none found; `PULSE_PROP*` env does not override a proplist entry given
explicitly at stream creation.

## Unverified

* Rebuilt Firefox with the patch + a physical rocker press (patch applies cleanly to the BASE checkout with
  `git apply --check`, but has not been compiled).
* Whether media.cubeb remote (audioipc) stream creation in the parent inherits the variable (launcher sets it in
  the parent process; audio streams are created in the parent/utility process, which inherit the env).

## Jolla bug report (not needed for the fix; optional hardening)

Title: module-stream-restore-nemo ignores sink inputs with an explicit module-stream-restore.id

module-meego-mainvolume only controls sink inputs whose restore key is `sink-input-by-media-role:<role>`.
Clients that set `module-stream-restore.id` (e.g. Firefox's cubeb, `cubeb-output-v1:<name>`) are not affected by
the volume keys even though they have `media.role = x-maemo`. Steps: play a stream with
`PULSE_PROP="module-stream-restore.id=foo"` (e.g. pacat), change `CurrentStep` of `com.Meego.MainVolume2`; the
stream stays at 100% while a default stream follows. Expected: main volume applies to all `x-maemo` role streams
regardless of the restore id.

## Phone verification (2026-12-17, build with 0009, ~/ffsfos-fs)
Looping tone page, `pactl list sink-inputs`, main volume step unchanged between runs:
- Stream of the new build with `CUBEB_PULSE_NO_STREAM_RESTORE_ID=1`: restore id `sink-input-by-media-role:x-maemo`, volume 44% (same as Moira, i.e. follows the rocker step).
- Stream of an older Firefox (without the fix) running at the same time: id `cubeb-output-v1:Nightly`, 100%.
Note: cargo does not notice edits of vendored crates; the objdir's `build/cubeb-sys`, `build/cubeb`, `build/cubeb-backend`, `build/cubeb-core` dirs and `libgkrust.a` had to be removed to force the rebuild. The compiled backend is `third_party/rust/cubeb-pulse` (not the copy under cubeb-sys).

## Verified on the installed package (2026-12-18, RPM firefox-sfos-164.0a1-1.sfos99.g4be2d223d1d8)
Installed with `devel-su rpm -Uvh --force`. Gotcha: the pre-upgrade Firefox process kept running and single-instance handover silently kept serving the old build — kill all `/opt/firefox-sfos` processes before testing. New processes carry `CUBEB_PULSE_NO_STREAM_RESTORE_ID=1` (set by the compiled `rpm/launcher.c`); the Firefox sink input then keys on `sink-input-by-media-role:x-maemo` and follows `com.Meego.MainVolume2` CurrentStep (0% -> 60% at step 6), i.e. the physical rocker. Without the env var the stream stays on `cubeb-output-v1:Nightly` at 100%.
