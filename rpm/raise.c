/*
 * Asks lipstick to raise the Firefox window, like mapplauncherd's single-instance does for stock apps.
 * Lipstick (WindowModel.raiseProcessWindow) only accepts callers whose process group is
 * "privileged", so this binary is installed setgid privileged. It does nothing else, takes no
 * arguments and ignores its environment. Started by firefox-sfos-openurl.
 */
#include <dbus/dbus.h>
#include <stdio.h>
#include <unistd.h>

int main(void) {
  char addr[128];
  /* libdbus ignores DBUS_SESSION_BUS_ADDRESS in a setgid process. */
  snprintf(addr, sizeof addr, "unix:path=/run/user/%d/dbus/user_bus_socket", (int)getuid());
  DBusConnection* c = dbus_connection_open_private(addr, NULL);
  if (!c) return 1;
  dbus_connection_set_exit_on_disconnect(c, 0);
  if (!dbus_bus_register(c, NULL)) return 1;
  DBusMessage* m = dbus_message_new_method_call("org.nemomobile.lipstick", "/WindowModel",
                                                "local.Lipstick.WindowModel", "raiseProcessWindow");
  const char* bin = "/opt/firefox-sfos/firefox";
  dbus_message_append_args(m, DBUS_TYPE_STRING, &bin, DBUS_TYPE_INVALID);
  DBusMessage* r = dbus_connection_send_with_reply_and_block(c, m, 2000, NULL);
  if (r) dbus_message_unref(r);
  dbus_message_unref(m);
  dbus_connection_close(c);
  return r ? 0 : 1;
}
