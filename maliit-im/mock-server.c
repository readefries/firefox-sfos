/*
 * Mock maliit-server for testing im-maliit.so off the real server: listens on
 * $MALIIT_IM_ADDRESS-style peer socket, logs everything the client sends and,
 * after showInputMethod, plays a scripted typing session back to the client.
 */
#include <gio/gio.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>

#define CLIENT_PATH "/com/meego/inputmethod/inputcontext"
#define CLIENT_IFACE "com.meego.inputmethod.inputcontext1"

static const char xml[] =
    "<node><interface name='com.meego.inputmethod.uiserver1'>"
    "<method name='activateContext'/><method name='showInputMethod'/><method name='hideInputMethod'/>"
    "<method name='mouseClickedOnPreedit'><arg type='i'/><arg type='i'/><arg type='i'/><arg type='i'/><arg type='i'/><arg type='i'/></method>"
    "<method name='setPreedit'><arg type='s'/><arg type='i'/></method>"
    "<method name='updateWidgetInformation'><arg type='a{sv}'/><arg type='b'/></method>"
    "<method name='reset'/>"
    "<method name='appOrientationAboutToChange'><arg type='i'/></method>"
    "<method name='appOrientationChanged'><arg type='i'/></method>"
    "<method name='setCopyPasteState'><arg type='b'/><arg type='b'/></method>"
    "<method name='processKeyEvent'><arg type='i'/><arg type='i'/><arg type='i'/><arg type='s'/><arg type='b'/><arg type='i'/><arg type='u'/><arg type='u'/><arg type='u'/></method>"
    "<method name='registerAttributeExtension'><arg type='i'/><arg type='s'/></method>"
    "<method name='unregisterAttributeExtension'><arg type='i'/></method>"
    "<method name='setExtendedAttribute'><arg type='i'/><arg type='s'/><arg type='s'/><arg type='s'/><arg type='v'/></method>"
    "<method name='loadPluginSettings'><arg type='s'/></method>"
    "</interface></node>";

static GDBusConnection *client;
static gboolean scripted;

#define V(...) g_variant_new(__VA_ARGS__)

static void call(const char *m, GVariant *p) {
  gchar *s = p ? g_variant_print(p, FALSE) : g_strdup("()");
  printf("MOCK -> client %s %s\n", m, s);
  fflush(stdout);
  g_free(s);
  g_dbus_connection_call(client, NULL, CLIENT_PATH, CLIENT_IFACE, m, p, NULL, G_DBUS_CALL_FLAGS_NONE, 2000,
                         NULL, NULL, NULL);
}

static void preedit(const char *s, int cur) {
  call("updatePreedit", V("(s@a(iii)iii)", s, g_variant_new_array(G_VARIANT_TYPE("(iii)"), NULL, 0), 0, 0, cur));
}
static void commit(const char *s, int rs, int rl) { call("commitString", V("(siii)", s, rs, rl, -1)); }
static void key(int type, int qtkey, const char *text) {
  call("keyEvent", V("(iiisbiy)", type, qtkey, 0, text, FALSE, 1, 0));
}

static int stepno;
static gboolean play(gpointer d) {
  switch (stepno++) {
    case 0: preedit("h", 1); break;
    case 1: preedit("he", 2); break;
    case 2: preedit("hel", 3); break;
    case 3: commit("hello ", 0, 0); break;
    case 4: preedit("wor", 3); break;
    case 5: commit("world ", 0, 0); break;
    case 6: preedit("teh", 3); break;
    case 7: commit("the", 0, 0); break;
    case 8: commit("X", -1, 1); break; /* replace the final 'e' */
    case 9: key(6, 0x01000003, "\b"); key(7, 0x01000003, "\b"); break; /* Backspace */
    case 10: key(6, 0x01000004, "\r"); key(7, 0x01000004, "\r"); break; /* Return */
    case 11: key(6, 0x41, "A"); key(7, 0x41, "A"); break; /* printable via keyEvent */
    case 12: commit("\xc3\x84\xf0\x9f\x98\x80", 0, 0); break; /* Ä😀 */
    case 13: preedit("abc", 3); break; /* left pending; the test resets */
    default: return G_SOURCE_REMOVE;
  }
  return G_SOURCE_CONTINUE;
}

static void handle(GDBusConnection *c, const gchar *sender, const gchar *path, const gchar *iface,
                   const gchar *method, GVariant *params, GDBusMethodInvocation *inv, gpointer d) {
  gchar *s = g_variant_print(params, FALSE);
  printf("MOCK <- client %s %s\n", method, s);
  fflush(stdout);
  g_free(s);
  if (!strcmp(method, "showInputMethod") && !scripted) {
    scripted = TRUE;
    call("setLanguage", V("(s)", "en"));
    call("updateInputMethodArea", V("(iiii)", 0, 1436, 1032, 836));
    g_timeout_add(700, play, NULL);
  }
  g_dbus_method_invocation_return_value(inv, NULL);
}

static const GDBusInterfaceVTable vt = {handle, NULL, NULL, {0}};

static gboolean new_conn(GDBusServer *srv, GDBusConnection *c, gpointer d) {
  GDBusNodeInfo *n = g_dbus_node_info_new_for_xml(xml, NULL);
  g_object_ref(c);
  client = c;
  g_dbus_connection_register_object(c, "/com/meego/inputmethod/uiserver1", n->interfaces[0], &vt, NULL, NULL,
                                    NULL);
  printf("MOCK client connected\n");
  fflush(stdout);
  return TRUE;
}

int main(int argc, char **argv) {
  const char *path = argc > 1 ? argv[1] : "mock.sock";
  gchar *addr = g_strdup_printf("unix:path=%s", path);
  gchar *guid = g_dbus_generate_guid();
  GError *err = NULL;
  GDBusServer *srv = g_dbus_server_new_sync(addr, G_DBUS_SERVER_FLAGS_NONE, guid, NULL, NULL, &err);
  if (!srv) {
    fprintf(stderr, "server: %s\n", err->message);
    return 1;
  }
  g_signal_connect(srv, "new-connection", G_CALLBACK(new_conn), NULL);
  g_dbus_server_start(srv);
  printf("MOCK listening on %s\n", g_dbus_server_get_client_address(srv));
  fflush(stdout);
  g_main_loop_run(g_main_loop_new(NULL, FALSE));
  return 0;
}
