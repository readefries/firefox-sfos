# Rotation

Findings on lipstick 0.37 (Sailfish 5):

* Wayland clients are not told the device orientation. For xdg-shell windows
  (`XdgWindowWrapper.qml`), when dconf `/desktop/lipstick-jolla-home/xdg_window_rotation` is true,
  lipstick rotates the window item itself and sends `xdg_toplevel.configure(w, h)` with swapped
  dimensions, fading out and in. Without it the window stays portrait. The key is off by default
  and Firefox cannot set it.
* `qt_extended_surface.set_content_orientation(mask)` is for the legacy `WindowWrapper` and takes a
  single orientation, not a mask. Sending it for an xdg surface corrupts lipstick's
  `clientOrientation`, so Firefox does not.
* The only angle hint is the `wl_output.geometry` transform: 0 portrait, 3 landscape, 2 inverted
  portrait, 1 inverted landscape. Qt angle = (4 - transform) * 90 % 360. GDK keeps the event
  private, so `maliit-im/im-maliit.c` binds its own wl_output on a private queue.
* Orientation source: `/lipstick/orientationLock` (portrait, portrait-inverted, landscape,
  landscape-inverted, dynamic) or the sensor. Inverted portrait is ignored when the screen is
  smaller than "Large".
* In landscape lipstick reserves ~86 px (cutout) so Firefox gets 2186x1032 (765x361 CSS px).
  `screen.width/height` stay at the portrait panel size.

Verified on a device with the dconf lock: portrait <-> landscape <-> landscape-inverted resizes the
window, bottom toolbox stays put, Maliit keyboard correct at 0/90/270. Not tested: real
accelerometer rotation, inverted portrait.
