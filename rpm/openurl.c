/*
 * D-Bus front for links that Sailfish apps send straight to the stock browser
 * (org.sailfishos.browser.ui /ui openUrl(as)). Activated by the service files
 * in rpm/dbus/, it takes the browser names, starts Firefox with the URLs and
 * exits after a few idle seconds. FFSFOS_OPENURL_NAMES (comma separated) and
 * FFSFOS_OPENURL_CMD override the names and the command, for testing.
 *
 * It also serves nl.readefries.FirefoxSfos.Raise (system D-Bus service file, `--raise` mode: owns only
 * that name), which the sandboxed Firefox launcher calls on every start: a second launch hands its URL
 * to the running Firefox and exits, so the existing window must be raised by the setgid
 * firefox-sfos-raise (FFSFOS_RAISE_CMD overrides it, for testing).
 */
#include <dbus/dbus.h>
#include <signal.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define IFACE "org.sailfishos.browser.ui"
#define IDLE_S 5
#define RAISE_NAME "nl.readefries.FirefoxSfos"

static time_t last;

static void launch(char** urls, int n) {
  const char* cmd = getenv("FFSFOS_OPENURL_CMD");
  if (!cmd) cmd = "/usr/bin/invoker";
  char* args[n + 8];
  int i = 0;
  args[i++] = (char*)cmd;
  if (!getenv("FFSFOS_OPENURL_CMD")) {
    args[i++] = "--type=generic";
    args[i++] = "--id=firefox-sfos";
    args[i++] = "/usr/bin/firefox-sfos";
  }
  for (int k = 0; k < n; k++) args[i++] = urls[k];
  args[i] = NULL;
  if (fork() == 0) {
    setsid();
    execv(cmd, args);
    _exit(127);
  }
}

static void raise_window(void) {
  const char* cmd = getenv("FFSFOS_RAISE_CMD");
  if (!cmd) cmd = "/usr/libexec/firefox-sfos-raise";
  if (fork() == 0) {
    execl(cmd, cmd, (char*)NULL);
    _exit(127);
  }
}

static DBusHandlerResult handle(DBusConnection* c, DBusMessage* m, void* d) {
  if (dbus_message_get_type(m) == DBUS_MESSAGE_TYPE_METHOD_CALL &&
      dbus_message_has_interface(m, RAISE_NAME) &&
      dbus_message_has_member(m, "Raise")) {
    last = time(NULL);
    raise_window();
    if (!dbus_message_get_no_reply(m)) {
      DBusMessage* r = dbus_message_new_method_return(m);
      dbus_connection_send(c, r, NULL);
      dbus_message_unref(r);
    }
    return DBUS_HANDLER_RESULT_HANDLED;
  }
  if (dbus_message_get_type(m) != DBUS_MESSAGE_TYPE_METHOD_CALL ||
      !dbus_message_has_interface(m, IFACE))
    return DBUS_HANDLER_RESULT_NOT_YET_HANDLED;
  last = time(NULL);
  if (dbus_message_has_member(m, "openUrl")) {
    char** urls = NULL;
    int n = 0;
    if (dbus_message_get_args(m, NULL, DBUS_TYPE_ARRAY, DBUS_TYPE_STRING,
                              &urls, &n, DBUS_TYPE_INVALID)) {
      launch(urls, n);
      dbus_free_string_array(urls);
    }
  } else if (dbus_message_has_member(m, "activateNewTabView") ||
             dbus_message_has_member(m, "openSettings")) {
    launch(NULL, 0);
  } else {
    return DBUS_HANDLER_RESULT_NOT_YET_HANDLED;
  }
  if (!dbus_message_get_no_reply(m)) {
    DBusMessage* r = dbus_message_new_method_return(m);
    dbus_connection_send(c, r, NULL);
    dbus_message_unref(r);
  }
  return DBUS_HANDLER_RESULT_HANDLED;
}

int main(int argc, char** argv) {
  signal(SIGCHLD, SIG_IGN);
  DBusConnection* c = dbus_bus_get(DBUS_BUS_SESSION, NULL);
  if (!c) return 1;
  const char* names = getenv("FFSFOS_OPENURL_NAMES");
  if (!names) {
    names = argc > 1 && !strcmp(argv[1], "--raise")
                ? RAISE_NAME
                : RAISE_NAME ",org.sailfishos.browser,org.sailfishos.browser.ui";
  }
  char* list = strdup(names);
  int owned = 0;
  for (char* s = list, *t; (t = strtok_r(s, ",", &s));) {
    int r = dbus_bus_request_name(c, t, DBUS_NAME_FLAG_DO_NOT_QUEUE, NULL);
    owned |= r == DBUS_REQUEST_NAME_REPLY_PRIMARY_OWNER;
  }
  if (!owned) return 1;
  DBusObjectPathVTable vt = {.message_function = handle};
  dbus_connection_register_fallback(c, "/", &vt, NULL);
  last = time(NULL);
  while (dbus_connection_read_write_dispatch(c, 1000) &&
         time(NULL) - last < IDLE_S)
    ;
  return 0;
}
