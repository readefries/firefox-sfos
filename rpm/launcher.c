/* ELF launcher: sailjail refuses to start shell scripts, so this replaces launcher.sh. */
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

#define D "/opt/firefox-sfos"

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
  setenv("GDK_BACKEND", "wayland", 1);
  setenv("MOZ_ENABLE_WAYLAND", "1", 1);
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
    int fd = open(buf, O_WRONLY | O_CREAT | O_TRUNC, 0600);
    if (fd >= 0) {
      dup2(fd, 1);
      dup2(fd, 2);
      close(fd);
    }
  }

  char* args[argc + 3];
  int n = 0;
  args[n++] = D "/firefox";
  args[n++] = "--name";
  args[n++] = "firefox-sfos";
  for (int i = 1; i < argc; i++) {
    args[n++] = argv[i];
  }
  args[n] = NULL;
  execv(args[0], args);
  perror("execv");
  return 127;
}
