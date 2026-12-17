/* ELF launcher: sailjail refuses to start shell scripts, so this replaces launcher.sh. */
#include <dbus/dbus.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#define D "/opt/firefox-sfos"

/* Lipstick only raises a window on request of a process in the privileged group, which a sandboxed
 * Firefox is not: ask the openurl helper (rpm/openurl.c) to do it, as single-instance does for stock apps. The call waits for the reply:
 * through the sandbox's D-Bus proxy a no-reply call followed by closing the connection was dropped. */
static void raise_existing_window(void) {
  DBusError err;
  dbus_error_init(&err);
  DBusConnection* c = dbus_bus_get_private(DBUS_BUS_SESSION, &err);
  if (!c) {
    fprintf(stderr, "raise: no session bus: %s\n", err.message);
    return;
  }
  dbus_connection_set_exit_on_disconnect(c, 0);
  DBusMessage* m = dbus_message_new_method_call("nl.readefries.FirefoxSfos", "/",
                                                "nl.readefries.FirefoxSfos", "Raise");
  /* Wait for the reply: the helper is D-Bus activated and a closing connection may drop the call. */
  DBusMessage* r = m ? dbus_connection_send_with_reply_and_block(c, m, 2000, &err) : NULL;
  if (!r) fprintf(stderr, "raise: %s\n", dbus_error_is_set(&err) ? err.message : "failed");
  if (r) dbus_message_unref(r);
  if (m) dbus_message_unref(m);
  dbus_error_free(&err);
  dbus_connection_close(c);
  dbus_connection_unref(c);
}

int main(int argc, char** argv) {
  char buf[512];
  char* run = getenv("XDG_RUNTIME_DIR");
  if (!run) {
    snprintf(buf, sizeof buf, "/run/user/%d", (int)getuid());
    setenv("XDG_RUNTIME_DIR", buf, 1);
    run = getenv("XDG_RUNTIME_DIR");
  }
  setenv("LD_LIBRARY_PATH", D "/sfoslib:" D, 1);
  setenv("WAYLAND_DISPLAY", "/run/display/wayland-0", 0);
  /* Matches the dbus-user.own rule in FirefoxSfos.permission. */
  setenv("MOZ_DBUS_APP_NAME", "firefox_sfos", 1);
  setenv("GDK_BACKEND", "wayland", 1);
  setenv("MOZ_ENABLE_WAYLAND", "1", 1);
  /* keep the default stream-restore key so the hardware volume keys reach Firefox audio */
  setenv("CUBEB_PULSE_NO_STREAM_RESTORE_ID", "1", 1);
  setenv("GTK_PATH", D "/sfoslib/gtk-3.0", 1);
  setenv("GDK_PIXBUF_MODULE_FILE", "/dev/null", 1);
  setenv("GTK_IM_MODULE", "maliit", 1);
  setenv("GTK_IM_MODULE_FILE", D "/sfoslib/immodules.cache", 1);
  snprintf(buf, sizeof buf, "unix:path=%s/dbus/user_bus_socket", run);
  setenv("DBUS_SESSION_BUS_ADDRESS", buf, 0);

  const char* cache = getenv("XDG_CACHE_HOME");
  const char* home = getenv("HOME");
  if (cache || home) {
    if (cache) {
      snprintf(buf, sizeof buf, "%s/firefox-sfos.log", cache);
    } else {
      snprintf(buf, sizeof buf, "%s/.cache/firefox-sfos.log", home);
    }
    /* Append: a second launch (which hands over to the running Firefox) must not truncate its log. */
    int fd = open(buf, O_WRONLY | O_CREAT | O_APPEND, 0600);
    struct stat ls;
    if (fd >= 0 && !fstat(fd, &ls) && ls.st_size > (4 << 20)) {
      if (ftruncate(fd, 0)) perror("ftruncate");
    }
    if (fd >= 0) {
      dup2(fd, 1);
      dup2(fd, 2);
      close(fd);
    }
  }

  raise_existing_window();

  /* The startup cache is keyed by the libxul build id, which an update that only changes omni.ja keeps:
   * purge it once whenever the installed omni.ja files change. */
  int purge = 0;
  struct stat st1, st2;
  if (!stat(D "/omni.ja", &st1) && !stat(D "/browser/omni.ja", &st2)) {
    char want[160], have[160] = "";
    snprintf(want, sizeof want, "%ld.%ld.%ld.%ld", (long)st1.st_mtime, (long)st1.st_size,
             (long)st2.st_mtime, (long)st2.st_size);
    char stamp[512];
    /* ~/.cache/mozilla is the cache directory the sailjail permission whitelists. */
    snprintf(stamp, sizeof stamp, "%s/.cache/mozilla/omni-stamp", home ? home : "/tmp");
    FILE* f = fopen(stamp, "r");
    if (f) {
      if (!fgets(have, sizeof have, f)) have[0] = 0;
      fclose(f);
    }
    if (strcmp(have, want)) {
      purge = 1;
      f = fopen(stamp, "w");
      if (f) {
        fputs(want, f);
        fclose(f);
      }
    }
  }

  char* args[argc + 4];
  int n = 0;
  args[n++] = D "/firefox";
  args[n++] = "--name";
  args[n++] = "firefox-sfos";
  if (purge) args[n++] = "-purgecaches";
  for (int i = 1; i < argc; i++) {
    args[n++] = argv[i];
  }
  args[n] = NULL;
  execv(args[0], args);
  perror("execv");
  return 127;
}
