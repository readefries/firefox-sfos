/*
 * GTK3 input method module talking to maliit-server (Sailfish OS on-screen
 * keyboard) over its D-Bus peer protocol, without needing the Wayland
 * text-input protocol (which lipstick does not offer).
 *
 * Protocol (see README.md):
 *   session bus: org.maliit.server /org/maliit/server/address
 *                property org.maliit.Server.Address.address -> peer address
 *   peer bus:    we call  com.meego.inputmethod.uiserver1 @ /com/meego/inputmethod/uiserver1
 *                server calls com.meego.inputmethod.inputcontext1 @ /com/meego/inputmethod/inputcontext
 */

#include <gtk/gtk.h>
#include <gdk/gdk.h>
#include <gdk/gdkkeysyms.h>
#include <gdk/gdkwayland.h>
#include <wayland-client.h>
#include <gio/gio.h>
#include <string.h>
#include <stdlib.h>
#include <stdio.h>
#include <stdarg.h>
#include <time.h>

#define MALIIT_CONTEXT_ID "maliit"

#define SERVER_NAME "org.maliit.server"
#define SERVER_ADDR_PATH "/org/maliit/server/address"
#define SERVER_ADDR_IFACE "org.maliit.Server.Address"
#define UISERVER_PATH "/com/meego/inputmethod/uiserver1"
#define UISERVER_IFACE "com.meego.inputmethod.uiserver1"
#define CLIENT_PATH "/com/meego/inputmethod/inputcontext"
#define CLIENT_IFACE "com.meego.inputmethod.inputcontext1"

#define HIDE_DELAY_MS 150
#define RECONNECT_MS 3000

/* Qt::InputMethodHint bits understood by the Sailfish keyboard */
enum {
  QT_IMH_HIDDEN_TEXT = 0x1,
  QT_IMH_SENSITIVE_DATA = 0x2,
  QT_IMH_NO_AUTO_UPPERCASE = 0x4,
  QT_IMH_PREFER_LOWERCASE = 0x20,
  QT_IMH_NO_PREDICTIVE_TEXT = 0x40,
  QT_IMH_DIGITS_ONLY = 0x10000,
  QT_IMH_FORMATTED_NUMBERS_ONLY = 0x20000,
  QT_IMH_UPPERCASE_ONLY = 0x40000,
  QT_IMH_LOWERCASE_ONLY = 0x80000,
  QT_IMH_DIALABLE_ONLY = 0x100000,
  QT_IMH_EMAIL_ONLY = 0x200000,
  QT_IMH_URL_ONLY = 0x400000,
};

/* Maliit::TextContentType */
enum {
  MALIIT_FREE_TEXT = 0,
  MALIIT_NUMBER = 1,
  MALIIT_PHONE = 2,
  MALIIT_EMAIL = 3,
  MALIIT_URL = 4,
};

static const char client_xml[] =
    "<node><interface name='" CLIENT_IFACE "'>"
    "<method name='activationLostEvent'/>"
    "<method name='imInitiatedHide'/>"
    "<method name='commitString'><arg type='s'/><arg type='i'/><arg type='i'/><arg type='i'/></method>"
    "<method name='updatePreedit'><arg type='s'/><arg type='a(iii)'/><arg type='i'/><arg type='i'/><arg type='i'/></method>"
    "<method name='keyEvent'><arg type='i'/><arg type='i'/><arg type='i'/><arg type='s'/><arg type='b'/><arg type='i'/><arg type='y'/></method>"
    "<method name='updateInputMethodArea'><arg type='i'/><arg type='i'/><arg type='i'/><arg type='i'/></method>"
    "<method name='setGlobalCorrectionEnabled'><arg type='b'/></method>"
    "<method name='preeditRectangle'><arg type='b' direction='out'/><arg type='i' direction='out'/><arg type='i' direction='out'/><arg type='i' direction='out'/><arg type='i' direction='out'/></method>"
    "<method name='setRedirectKeys'><arg type='b'/></method>"
    "<method name='setDetectableAutoRepeat'><arg type='b'/></method>"
    "<method name='setSelection'><arg type='i'/><arg type='i'/></method>"
    "<method name='selection'><arg type='b' direction='out'/><arg type='s' direction='out'/></method>"
    "<method name='setLanguage'><arg type='s'/></method>"
    "<method name='notifyExtendedAttributeChanged'><arg type='i'/><arg type='s'/><arg type='s'/><arg type='s'/><arg type='v'/></method>"
    "<method name='pluginSettingsLoaded'><arg type='a(sssia(ssibva{sv}))'/></method>"
    "</interface></node>";

typedef struct _MaliitIMContext {
  GtkIMContext parent;

  GdkWindow *client_window;
  gboolean focused;

  gchar *preedit;
  gint preedit_cursor; /* in characters */

  gchar *surrounding;
  gint surrounding_cursor; /* byte index */

  guint push_id;
} MaliitIMContext;

typedef struct _MaliitIMContextClass {
  GtkIMContextClass parent_class;
} MaliitIMContextClass;

GType maliit_im_context_get_type(void);
static void maliit_im_context_class_init(MaliitIMContextClass *klass);
static void maliit_im_context_init(MaliitIMContext *self);
static void maliit_im_context_class_finalize(MaliitIMContextClass *klass);

G_DEFINE_DYNAMIC_TYPE(MaliitIMContext, maliit_im_context, GTK_TYPE_IM_CONTEXT)

#define MALIIT_IM_CONTEXT(o) ((MaliitIMContext *)(o))

static struct {
  GDBusConnection *conn;
  GDBusNodeInfo *node;
  guint reg_id;
  gboolean connecting;
  gboolean active; /* server knows us as the active client */
  gboolean shown;  /* we asked the server to show the keyboard */
  guint pending_resets;
  guint hide_id;
  guint retry_id;
  MaliitIMContext *focus;
  GdkRectangle area;
  gint64 last_attempt;
  GVariant *last_state; /* last widget state sent, to skip duplicates */
  gint angle;           /* last orientation announced */
} C;

/* The server's follow-up calls (replacement preedit/commit) are computed against its text model
   *after* a Backspace/Return it just sent. Key events reach Gecko asynchronously through the GDK
   queue and Gecko's selection cache updates later still, so calls arriving behind a key are held
   until Gecko reacted to the key's selection change by resetting the context (or a timeout). */
#define KEY_BARRIER_MS 300

typedef struct {
  gchar *method;
  GVariant *params;
} HeldCall;

static struct {
  gboolean active;
  guint timer_id;
  GQueue held;
} B;

static FILE *log_file;
static gboolean log_init_done;

static void dbg(const char *fmt, ...) G_GNUC_PRINTF(1, 2);
static void dbg(const char *fmt, ...) {
  if (!log_init_done) {
    log_init_done = TRUE;
    const char *path = g_getenv("MALIIT_IM_LOG");
    if (path && *path) {
      log_file = strcmp(path, "-") ? fopen(path, "a") : stderr;
      if (log_file && log_file != stderr) setvbuf(log_file, NULL, _IOLBF, 0);
    }
  }
  if (!log_file) return;
  va_list ap;
  va_start(ap, fmt);
  gchar *msg = g_strdup_vprintf(fmt, ap);
  va_end(ap);
  struct timespec ts;
  clock_gettime(CLOCK_MONOTONIC, &ts);
  fprintf(log_file, "[%ld.%03ld] %s\n", (long)ts.tv_sec, ts.tv_nsec / 1000000, msg);
  g_free(msg);
}

/* ---------- helpers ---------- */

static glong utf8_to_utf16_offset(const gchar *text, glong byte_index) {
  glong n = 0;
  const gchar *p = text, *end = text + byte_index;
  while (p < end && *p) {
    gunichar c = g_utf8_get_char(p);
    n += c > 0xFFFF ? 2 : 1;
    p = g_utf8_next_char(p);
  }
  return n;
}

static guint qt_key_to_keysym(gint key) {
  switch (key) {
    case 0x01000000: return GDK_KEY_Escape;
    case 0x01000001: return GDK_KEY_Tab;
    case 0x01000002: return GDK_KEY_ISO_Left_Tab;
    case 0x01000003: return GDK_KEY_BackSpace;
    case 0x01000004: return GDK_KEY_Return;
    case 0x01000005: return GDK_KEY_KP_Enter;
    case 0x01000006: return GDK_KEY_Insert;
    case 0x01000007: return GDK_KEY_Delete;
    case 0x01000010: return GDK_KEY_Home;
    case 0x01000011: return GDK_KEY_End;
    case 0x01000012: return GDK_KEY_Left;
    case 0x01000013: return GDK_KEY_Up;
    case 0x01000014: return GDK_KEY_Right;
    case 0x01000015: return GDK_KEY_Down;
    case 0x01000016: return GDK_KEY_Page_Up;
    case 0x01000017: return GDK_KEY_Page_Down;
    default: break;
  }
  if (key >= 0x20 && key <= 0x7e) return (guint)key;
  return 0;
}

static guint qt_mods_to_gdk(gint m) {
  guint s = 0;
  if (m & 0x02000000) s |= GDK_SHIFT_MASK;
  if (m & 0x04000000) s |= GDK_CONTROL_MASK;
  if (m & 0x08000000) s |= GDK_MOD1_MASK;
  return s;
}

static void send_fake_key(GdkWindow *win, guint keyval, guint state, gboolean press) {
  GdkDisplay *display = gdk_window_get_display(win);
  GdkSeat *seat = gdk_display_get_default_seat(display);
  GdkDevice *kbd = seat ? gdk_seat_get_keyboard(seat) : NULL;
  GdkKeymapKey *keys = NULL;
  gint n = 0;
  guint16 hw = 0;
  guint8 group = 0;
  if (gdk_keymap_get_entries_for_keyval(gdk_keymap_get_for_display(display), keyval, &keys, &n) && n > 0) {
    hw = keys[0].keycode;
    group = keys[0].group;
  }
  g_free(keys);

  GdkEvent *ev = gdk_event_new(press ? GDK_KEY_PRESS : GDK_KEY_RELEASE);
  ev->key.window = g_object_ref(win);
  ev->key.send_event = TRUE; /* marks it as ours: filter_keypress ignores it */
  ev->key.time = (guint32)(g_get_monotonic_time() / 1000);
  ev->key.state = state;
  ev->key.keyval = keyval;
  ev->key.hardware_keycode = hw;
  ev->key.group = group;
  ev->key.is_modifier = FALSE;
  ev->key.length = 0;
  ev->key.string = g_strdup("");
  if (kbd) {
    gdk_event_set_device(ev, kbd);
    gdk_event_set_source_device(ev, kbd);
  }
  gdk_event_put(ev);
  gdk_event_free(ev);
}

/* ---------- calls to the server ---------- */

static void call_done(GObject *src, GAsyncResult *res, gpointer data) {
  GError *err = NULL;
  GVariant *v = g_dbus_connection_call_finish(G_DBUS_CONNECTION(src), res, &err);
  if (!v) {
    dbg("call %s failed: %s", (const char *)data, err->message);
    g_error_free(err);
  } else {
    g_variant_unref(v);
  }
}

static void reset_done(GObject *src, GAsyncResult *res, gpointer data) {
  call_done(src, res, data);
  if (C.pending_resets) C.pending_resets--;
}

static void server_call(const char *method, GVariant *params, GAsyncReadyCallback cb) {
  if (!C.conn) {
    if (params) g_variant_unref(g_variant_ref_sink(params));
    return;
  }
  if (log_file) {
    gchar *p = params ? g_variant_print(params, FALSE) : NULL;
    dbg("-> %s %s", method, p ? p : "()");
    g_free(p);
  }
  g_dbus_connection_call(C.conn, NULL, UISERVER_PATH, UISERVER_IFACE, method, params, NULL,
                         G_DBUS_CALL_FLAGS_NO_AUTO_START, -1, NULL, cb ? cb : call_done,
                         (gpointer)method);
}

static void cancel_hide(void) {
  if (C.hide_id) {
    g_source_remove(C.hide_id);
    C.hide_id = 0;
  }
}

/* ---------- widget state ---------- */

static GVariant *build_state(MaliitIMContext *self, gboolean focus_state) {
  GVariantBuilder b;
  g_variant_builder_init(&b, G_VARIANT_TYPE("a{sv}"));
  g_variant_builder_add(&b, "{sv}", "focusState", g_variant_new_boolean(focus_state));
  if (focus_state) {
    GtkInputPurpose purpose = GTK_INPUT_PURPOSE_FREE_FORM;
    GtkInputHints hints = 0;
    g_object_get(self, "input-purpose", &purpose, "input-hints", &hints, NULL);

    gint content = MALIIT_FREE_TEXT;
    guint qt_hints = 0;
    gboolean hidden = FALSE, autocap = TRUE, predict = TRUE;
    switch (purpose) {
      case GTK_INPUT_PURPOSE_DIGITS:
      case GTK_INPUT_PURPOSE_PIN:
        content = MALIIT_NUMBER;
        qt_hints |= QT_IMH_DIGITS_ONLY;
        break;
      case GTK_INPUT_PURPOSE_NUMBER:
        content = MALIIT_NUMBER;
        qt_hints |= QT_IMH_FORMATTED_NUMBERS_ONLY;
        break;
      case GTK_INPUT_PURPOSE_PHONE:
        content = MALIIT_PHONE;
        qt_hints |= QT_IMH_DIALABLE_ONLY;
        break;
      case GTK_INPUT_PURPOSE_EMAIL:
        content = MALIIT_EMAIL;
        qt_hints |= QT_IMH_EMAIL_ONLY;
        break;
      case GTK_INPUT_PURPOSE_URL:
        content = MALIIT_URL;
        qt_hints |= QT_IMH_URL_ONLY;
        break;
      default:
        break;
    }
    if (purpose == GTK_INPUT_PURPOSE_PASSWORD || purpose == GTK_INPUT_PURPOSE_PIN) {
      hidden = TRUE;
      qt_hints |= QT_IMH_HIDDEN_TEXT | QT_IMH_SENSITIVE_DATA;
    }
    if (purpose != GTK_INPUT_PURPOSE_FREE_FORM && purpose != GTK_INPUT_PURPOSE_ALPHA &&
        purpose != GTK_INPUT_PURPOSE_NAME)
      autocap = FALSE;
    if (hints & GTK_INPUT_HINT_LOWERCASE) {
      autocap = FALSE;
      qt_hints |= QT_IMH_PREFER_LOWERCASE;
    }
    if (hints & (GTK_INPUT_HINT_UPPERCASE_SENTENCES | GTK_INPUT_HINT_UPPERCASE_WORDS))
      autocap = TRUE;
    if (!autocap) qt_hints |= QT_IMH_NO_AUTO_UPPERCASE;
    if ((hints & GTK_INPUT_HINT_NO_SPELLCHECK) || hidden || content != MALIIT_FREE_TEXT) {
      predict = FALSE;
      qt_hints |= QT_IMH_NO_PREDICTIVE_TEXT;
    }

    const gchar *text = self->surrounding ? self->surrounding : "";
    gint idx = CLAMP(self->surrounding_cursor, 0, (gint)strlen(text));
    gint cursor = (gint)utf8_to_utf16_offset(text, idx);

    g_variant_builder_add(&b, "{sv}", "surroundingText", g_variant_new_string(text));
    g_variant_builder_add(&b, "{sv}", "cursorPosition", g_variant_new_int32(cursor));
    g_variant_builder_add(&b, "{sv}", "anchorPosition", g_variant_new_int32(cursor));
    g_variant_builder_add(&b, "{sv}", "contentType", g_variant_new_int32(content));
    g_variant_builder_add(&b, "{sv}", "autocapitalizationEnabled", g_variant_new_boolean(autocap));
    g_variant_builder_add(&b, "{sv}", "hiddenText", g_variant_new_boolean(hidden));
    g_variant_builder_add(&b, "{sv}", "predictionEnabled", g_variant_new_boolean(predict));
    g_variant_builder_add(&b, "{sv}", "maliit-inputmethod-hints", g_variant_new_int32((gint)qt_hints));
    g_variant_builder_add(&b, "{sv}", "enterKeyType", g_variant_new_int32(0));
    g_variant_builder_add(&b, "{sv}", "hasSelection", g_variant_new_boolean(FALSE));
    g_variant_builder_add(&b, "{sv}", "toolbarId", g_variant_new_int32(0));
  }
  return g_variant_builder_end(&b);
}

static void send_state(MaliitIMContext *self, gboolean focus_state, gboolean focus_changed) {
  GVariant *state = g_variant_ref_sink(build_state(self, focus_state));
  if (!focus_changed && C.last_state && g_variant_equal(state, C.last_state)) {
    g_variant_unref(state);
    return;
  }
  g_clear_pointer(&C.last_state, g_variant_unref);
  C.last_state = g_variant_ref(state);
  server_call("updateWidgetInformation", g_variant_new("(@a{sv}b)", state, focus_changed), NULL);
  g_variant_unref(state);
}

static gboolean push_idle(gpointer data) {
  MaliitIMContext *self = data;
  self->push_id = 0;
  if (C.focus != self || !C.conn) return G_SOURCE_REMOVE;
  gboolean ret = FALSE;
  g_signal_emit_by_name(self, "retrieve-surrounding", &ret);
  if (C.focus == self) send_state(self, TRUE, FALSE);
  return G_SOURCE_REMOVE;
}

static void schedule_push(MaliitIMContext *self) {
  if (C.focus == self && !self->push_id) self->push_id = g_idle_add(push_idle, self);
}

static void server_show(MaliitIMContext *self) {
  GtkInputHints hints = 0;
  g_object_get(self, "input-hints", &hints, NULL);
  if (hints & GTK_INPUT_HINT_INHIBIT_OSK) return;
  server_call("showInputMethod", NULL, NULL);
  C.shown = TRUE;
}

/* lipstick rotates xdg windows itself and reports the rotation only through the wl_output
   transform (0 portrait, 3 landscape, 2 inverted portrait, 1 inverted landscape). GDK keeps that
   event to itself, so bind a private wl_output on its own event queue and poll it. */
static struct {
  struct wl_event_queue *queue;
  struct wl_output *output;
  gint transform;
  gboolean tried;
  guint poll_id;
} W;

static void wl_out_geometry(void *d, struct wl_output *o, int32_t x, int32_t y, int32_t pw, int32_t ph,
                            int32_t sp, const char *make, const char *model, int32_t transform) {
  W.transform = transform;
}
static void wl_out_mode(void *d, struct wl_output *o, uint32_t f, int32_t w, int32_t h, int32_t r) {}
static void wl_out_done(void *d, struct wl_output *o) {}
static void wl_out_scale(void *d, struct wl_output *o, int32_t f) {}
static const struct wl_output_listener out_listener = {wl_out_geometry, wl_out_mode, wl_out_done,
                                                       wl_out_scale, NULL, NULL};

static void reg_global(void *d, struct wl_registry *reg, uint32_t name, const char *iface, uint32_t ver) {
  if (!W.output && !strcmp(iface, "wl_output")) {
    W.output = wl_registry_bind(reg, name, &wl_output_interface, ver < 2 ? ver : 2);
    wl_proxy_set_queue((struct wl_proxy *)W.output, W.queue);
    wl_output_add_listener(W.output, &out_listener, NULL);
  }
}
static void reg_remove(void *d, struct wl_registry *reg, uint32_t name) {}
static const struct wl_registry_listener reg_listener = {reg_global, reg_remove};

static void wl_output_setup(GdkDisplay *display) {
  if (W.tried) return;
  W.tried = TRUE;
  if (!GDK_IS_WAYLAND_DISPLAY(display)) return;
  struct wl_display *wd = gdk_wayland_display_get_wl_display(display);
  W.queue = wl_display_create_queue(wd);
  struct wl_display *wrap = wl_proxy_create_wrapper(wd);
  wl_proxy_set_queue((struct wl_proxy *)wrap, W.queue);
  struct wl_registry *reg = wl_display_get_registry(wrap);
  wl_registry_add_listener(reg, &reg_listener, NULL);
  wl_display_roundtrip_queue(wd, W.queue);
  wl_display_roundtrip_queue(wd, W.queue);
  wl_proxy_wrapper_destroy(wrap);
  dbg("wl_output %p transform %d", (void *)W.output, W.transform);
}

static gint wl_output_angle(GdkDisplay *display) {
  wl_output_setup(display);
  if (!W.queue) return -1;
  wl_display_dispatch_queue_pending(gdk_wayland_display_get_wl_display(display), W.queue);
  return ((4 - W.transform) % 4) * 90;
}

/* maliit-server keeps the orientation announced by the last client; without this the keyboard
   comes up in whatever orientation another app left it in. Angles follow Qt: 0 = portrait. */
static void send_orientation(MaliitIMContext *self) {
  gint angle = 0;
  const char *env = g_getenv("MALIIT_IM_ORIENTATION");
  if (env) {
    angle = atoi(env);
  } else if (self->client_window) {
    GdkWindow *top = gdk_window_get_effective_toplevel(self->client_window);
    gint a = wl_output_angle(gdk_window_get_display(top));
    gboolean wide = gdk_window_get_width(top) > gdk_window_get_height(top);
    if (a >= 0 && (a % 180 == 90) == wide) angle = a;
    else if (wide) angle = 90;
  }
  C.angle = angle;
  server_call("appOrientationAboutToChange", g_variant_new("(i)", angle), NULL);
  server_call("appOrientationChanged", g_variant_new("(i)", angle), NULL);
}

/* The rotation arrives as a configure of the toplevel, so follow it while we are the active client. */
static gboolean orientation_poll(gpointer data) {
  if (!C.active || !C.focus || !C.focus->client_window || g_getenv("MALIIT_IM_ORIENTATION")) {
    W.poll_id = 0;
    return G_SOURCE_REMOVE;
  }
  GdkWindow *top = gdk_window_get_effective_toplevel(C.focus->client_window);
  gint a = wl_output_angle(gdk_window_get_display(top));
  gboolean wide = gdk_window_get_width(top) > gdk_window_get_height(top);
  if (a >= 0 && (a % 180 == 90) == wide && a != C.angle) send_orientation(C.focus);
  else if (a < 0 && wide != (C.angle == 90)) send_orientation(C.focus);
  return G_SOURCE_CONTINUE;
}

static void activate_focus(void) {
  if (!C.conn || !C.focus) return;
  cancel_hide();
  if (!C.active) {
    server_call("activateContext", NULL, NULL);
    C.active = TRUE;
  }
  send_orientation(C.focus);
  if (!W.poll_id) W.poll_id = g_timeout_add(300, orientation_poll, NULL);
  send_state(C.focus, TRUE, TRUE);
  server_show(C.focus);
  schedule_push(C.focus);
}

/* ---------- calls from the server ---------- */

static void ctx_set_preedit(MaliitIMContext *self, const gchar *text, gint cursor) {
  gboolean had = self->preedit && *self->preedit;
  gboolean has = text && *text;
  dbg("preedit '%s' cursor=%d (had=%d)", text ? text : "", cursor, had);
  g_free(self->preedit);
  self->preedit = g_strdup(text ? text : "");
  self->preedit_cursor = cursor;
  if (!had && has) g_signal_emit_by_name(self, "preedit-start");
  if (had || has) g_signal_emit_by_name(self, "preedit-changed");
  if (had && !has) g_signal_emit_by_name(self, "preedit-end");
}

static void start_key_barrier(void);
static void end_key_barrier(void);
static gboolean ctx_replace_surrounding(MaliitIMContext *self, gint start, gint length) {
  if (length <= 0) return TRUE;
  gboolean ret = FALSE;
  g_signal_emit_by_name(self, "delete-surrounding", start, length, &ret);
  if (!ret) dbg("delete-surrounding(%d, %d) failed", start, length);
  return ret;
}

/* The server's idea of the text is out of date: make it fetch ours again. */
static void resync_server(MaliitIMContext *self) {
  g_clear_pointer(&C.last_state, g_variant_unref);
  schedule_push(self);
}

static void ctx_commit(MaliitIMContext *self, const gchar *text, gint repl_start, gint repl_len) {
  gboolean had = self->preedit && *self->preedit;
  if (had) {
    g_free(self->preedit);
    self->preedit = g_strdup("");
    self->preedit_cursor = 0;
  }
  gboolean replaced = ctx_replace_surrounding(self, repl_start, repl_len);
  if (replaced) {
    if (text && *text) g_signal_emit_by_name(self, "commit", text);
  } else {
    resync_server(self);
  }
  if (had) {
    g_signal_emit_by_name(self, "preedit-changed");
    g_signal_emit_by_name(self, "preedit-end");
  }
  schedule_push(self);
}

static void apply_server_call(const gchar *method, GVariant *params);

static gboolean barrier_timeout(gpointer d) {
  B.timer_id = 0;
  end_key_barrier();
  return G_SOURCE_REMOVE;
}

static gboolean barrier_end_idle(gpointer d) {
  end_key_barrier();
  return G_SOURCE_REMOVE;
}

static void start_key_barrier(void) {
  B.active = TRUE;
  if (B.timer_id) g_source_remove(B.timer_id);
  B.timer_id = g_timeout_add(KEY_BARRIER_MS, barrier_timeout, NULL);
}

static void held_call_free(HeldCall *h) {
  g_free(h->method);
  g_variant_unref(h->params);
  g_free(h);
}

static void clear_key_barrier(void) {
  B.active = FALSE;
  if (B.timer_id) g_source_remove(B.timer_id);
  B.timer_id = 0;
  HeldCall *h;
  while ((h = g_queue_pop_head(&B.held))) held_call_free(h);
}

static void end_key_barrier(void) {
  if (!B.active) return;
  B.active = FALSE;
  if (B.timer_id) g_source_remove(B.timer_id);
  B.timer_id = 0;
  HeldCall *h;
  while (!B.active && (h = g_queue_pop_head(&B.held))) {
    dbg("applying held %s", h->method);
    apply_server_call(h->method, h->params);
    held_call_free(h);
  }
}

static void handle_key_event(MaliitIMContext *self, gint type, gint key, gint mods, const gchar *text,
                             gint req) {
  /* Qt::KeyPress = 6, Qt::KeyRelease = 7; request type 1 = signal only */
  if (req == 1 || !self->client_window) return;
  gboolean press = type == 6;
  guint sym = qt_key_to_keysym(key);
  gboolean printable = text && *text && (guchar)text[0] >= 0x20 && text[0] != 0x7f;
  if (printable && (key < 0x01000000) && !(mods & 0x04000000)) {
    if (press) ctx_commit(self, text, 0, 0);
    return;
  }
  if (!sym) return;
  send_fake_key(self->client_window, sym, qt_mods_to_gdk(mods), press);
  start_key_barrier();
}

/* A reopened word is replaced by itself; if the text before the caret differs, the server worked
   from an outdated copy of the field and applying it would duplicate or eat text. */
static gboolean reopen_matches(MaliitIMContext *self, const gchar *s, gint rs, gint rl) {
  if (rl <= 0 || rs != -rl) return TRUE;
  gboolean ret = FALSE;
  g_signal_emit_by_name(self, "retrieve-surrounding", &ret);
  if (!self->surrounding) return TRUE;
  gint idx = CLAMP(self->surrounding_cursor, 0, (gint)strlen(self->surrounding));
  gchar *before = g_strndup(self->surrounding, idx);
  glong n = g_utf8_strlen(before, -1);
  gboolean ok = n >= g_utf8_strlen(s, -1) && g_str_has_suffix(before, s);
  g_free(before);
  if (!ok) dbg("reopen of '%s' does not match the field", s);
  return ok;
}

static void apply_server_call(const gchar *method, GVariant *params) {
  MaliitIMContext *f = C.focus;
  if (!strcmp(method, "commitString")) {
    const gchar *s;
    gint rs, rl, cp;
    g_variant_get(params, "(&siii)", &s, &rs, &rl, &cp);
    if (f && !C.pending_resets) ctx_commit(f, s, rs, rl);
  } else if (!strcmp(method, "updatePreedit")) {
    const gchar *s;
    gint rs, rl, cp;
    g_variant_get(params, "(&s@a(iii)iii)", &s, NULL, &rs, &rl, &cp);
    if (f && !C.pending_resets) {
      if (reopen_matches(f, s, rs, rl) && ctx_replace_surrounding(f, rs, rl)) {
        glong len = g_utf8_strlen(s, -1);
        ctx_set_preedit(f, s, cp >= 0 && cp <= len ? cp : (gint)len);
      } else {
        ctx_set_preedit(f, "", 0);
        /* the server still believes in its preedit; make it drop it */
        server_call("reset", NULL, NULL);
        resync_server(f);
      }
    }
  } else if (!strcmp(method, "keyEvent")) {
    gint type, key, mods, count;
    const gchar *s;
    gboolean rep;
    guchar req;
    g_variant_get(params, "(iii&sbiy)", &type, &key, &mods, &s, &rep, &count, &req);
    if (f) handle_key_event(f, type, key, mods, s, req);
  }
}

static void handle_method(GDBusConnection *conn, const gchar *sender, const gchar *path,
                          const gchar *iface, const gchar *method, GVariant *params,
                          GDBusMethodInvocation *inv, gpointer data) {
  gchar *p = g_variant_print(params, FALSE);
  dbg("<- %s %s", method, p);
  g_free(p);
  GVariant *reply = NULL;

  if (!strcmp(method, "commitString") || !strcmp(method, "updatePreedit") ||
      !strcmp(method, "keyEvent")) {
    gboolean key_after_key = !strcmp(method, "keyEvent") && g_queue_is_empty(&B.held);
    if (B.active && !key_after_key) {
      HeldCall *h = g_new0(HeldCall, 1);
      h->method = g_strdup(method);
      h->params = g_variant_ref_sink(g_variant_ref(params));
      g_queue_push_tail(&B.held, h);
      dbg("held %s behind key event", method);
    } else {
      apply_server_call(method, params);
    }
  } else if (!strcmp(method, "activationLostEvent")) {
    C.active = FALSE;
    C.shown = FALSE;
    memset(&C.area, 0, sizeof C.area);
  } else if (!strcmp(method, "imInitiatedHide")) {
    C.shown = FALSE;
  } else if (!strcmp(method, "updateInputMethodArea")) {
    g_variant_get(params, "(iiii)", &C.area.x, &C.area.y, &C.area.width, &C.area.height);
  } else if (!strcmp(method, "preeditRectangle")) {
    reply = g_variant_new("(biiii)", FALSE, 0, 0, 0, 0);
  } else if (!strcmp(method, "selection")) {
    reply = g_variant_new("(bs)", FALSE, "");
  }
  /* setGlobalCorrectionEnabled, setRedirectKeys, setDetectableAutoRepeat,
     setSelection, setLanguage, notifyExtendedAttributeChanged and
     pluginSettingsLoaded are accepted and ignored. */
  g_dbus_method_invocation_return_value(inv, reply);
}

static const GDBusInterfaceVTable vtable = {handle_method, NULL, NULL, {0}};

/* ---------- connection management ---------- */

static void try_connect(void);

static gboolean retry_cb(gpointer d) {
  C.retry_id = 0;
  if (C.focus) try_connect();
  return G_SOURCE_REMOVE;
}

static void connect_failed(const char *why) {
  dbg("connect failed: %s", why);
  C.connecting = FALSE;
  if (C.focus && !C.retry_id) C.retry_id = g_timeout_add(RECONNECT_MS, retry_cb, NULL);
}

static void on_closed(GDBusConnection *conn, gboolean remote, GError *err, gpointer d) {
  dbg("peer connection closed: %s", err ? err->message : "-");
  if (conn != C.conn) return;
  if (C.reg_id) C.reg_id = 0;
  g_clear_object(&C.conn);
  g_clear_pointer(&C.last_state, g_variant_unref);
  C.active = FALSE;
  C.shown = FALSE;
  C.pending_resets = 0;
  clear_key_barrier();
  memset(&C.area, 0, sizeof C.area);
  if (C.focus && !C.retry_id) C.retry_id = g_timeout_add(RECONNECT_MS, retry_cb, NULL);
}

static void on_peer(GObject *src, GAsyncResult *res, gpointer d) {
  GError *err = NULL;
  GDBusConnection *c = g_dbus_connection_new_for_address_finish(res, &err);
  if (!c) {
    connect_failed(err->message);
    g_error_free(err);
    return;
  }
  C.connecting = FALSE;
  C.conn = c;
  g_dbus_connection_set_exit_on_close(c, FALSE);
  g_signal_connect(c, "closed", G_CALLBACK(on_closed), NULL);
  if (!C.node) C.node = g_dbus_node_info_new_for_xml(client_xml, NULL);
  C.reg_id = g_dbus_connection_register_object(c, CLIENT_PATH, C.node->interfaces[0], &vtable, NULL,
                                               NULL, &err);
  if (!C.reg_id) {
    dbg("register_object failed: %s", err->message);
    g_error_free(err);
  }
  g_dbus_connection_start_message_processing(c);
  dbg("connected to maliit-server peer");
  C.active = FALSE;
  server_call("registerAttributeExtension", g_variant_new("(is)", 0, ""), NULL);
  activate_focus();
}

static void open_peer(const gchar *address) {
  dbg("peer address %s", address);
  g_dbus_connection_new_for_address(
      address,
      G_DBUS_CONNECTION_FLAGS_AUTHENTICATION_CLIENT | G_DBUS_CONNECTION_FLAGS_DELAY_MESSAGE_PROCESSING,
      NULL, NULL, on_peer, NULL);
}

static void on_addr_reply(GObject *src, GAsyncResult *res, gpointer d) {
  GDBusConnection *bus = G_DBUS_CONNECTION(src);
  GError *err = NULL;
  GVariant *v = g_dbus_connection_call_finish(bus, res, &err);
  g_dbus_connection_close(bus, NULL, NULL, NULL);
  g_object_unref(bus);
  if (!v) {
    connect_failed(err->message);
    g_error_free(err);
    return;
  }
  GVariant *inner = NULL;
  g_variant_get(v, "(v)", &inner);
  gchar *address = NULL;
  if (inner && g_variant_is_of_type(inner, G_VARIANT_TYPE_STRING))
    address = g_variant_dup_string(inner, NULL);
  if (inner) g_variant_unref(inner);
  g_variant_unref(v);
  if (!address || !*address) {
    g_free(address);
    connect_failed("empty address");
    return;
  }
  open_peer(address);
  g_free(address);
}

static void on_bus(GObject *src, GAsyncResult *res, gpointer d) {
  GError *err = NULL;
  GDBusConnection *bus = g_dbus_connection_new_for_address_finish(res, &err);
  if (!bus) {
    /* No session bus reachable: fall back to the well-known socket path. */
    gchar *path = g_build_filename(g_get_user_runtime_dir(), "maliit-server", "dbus-socket", NULL);
    gchar *addr = g_strdup_printf("unix:path=%s", path);
    dbg("session bus failed (%s), trying %s", err->message, addr);
    g_error_free(err);
    open_peer(addr);
    g_free(addr);
    g_free(path);
    return;
  }
  g_dbus_connection_call(bus, SERVER_NAME, SERVER_ADDR_PATH, "org.freedesktop.DBus.Properties", "Get",
                         g_variant_new("(ss)", SERVER_ADDR_IFACE, "address"), G_VARIANT_TYPE("(v)"),
                         G_DBUS_CALL_FLAGS_NONE, 5000, NULL, on_addr_reply, NULL);
}

static void try_connect(void) {
  if (C.conn || C.connecting) return;
  gint64 now = g_get_monotonic_time();
  if (now - C.last_attempt < 500000) {
    if (C.focus && !C.retry_id) C.retry_id = g_timeout_add(RECONNECT_MS, retry_cb, NULL);
    return;
  }
  C.last_attempt = now;
  C.connecting = TRUE;
  const gchar *direct = g_getenv("MALIIT_IM_ADDRESS");
  if (direct && *direct) {
    open_peer(direct);
    return;
  }
  gchar *addr = NULL;
  const gchar *env = g_getenv("DBUS_SESSION_BUS_ADDRESS");
  if (env && *env)
    addr = g_strdup(env);
  else
    addr = g_strdup_printf("unix:path=%s/dbus/user_bus_socket", g_get_user_runtime_dir());
  dbg("connecting: session bus %s", addr);
  g_dbus_connection_new_for_address(
      addr,
      G_DBUS_CONNECTION_FLAGS_AUTHENTICATION_CLIENT | G_DBUS_CONNECTION_FLAGS_MESSAGE_BUS_CONNECTION,
      NULL, NULL, on_bus, NULL);
  g_free(addr);
}

/* ---------- GtkIMContext implementation ---------- */

static gboolean hide_cb(gpointer d) {
  C.hide_id = 0;
  if (!C.focus && C.conn) {
    server_call("hideInputMethod", NULL, NULL);
    C.shown = FALSE;
  }
  return G_SOURCE_REMOVE;
}

static void maliit_set_client_window(GtkIMContext *ctx, GdkWindow *window) {
  MaliitIMContext *self = MALIIT_IM_CONTEXT(ctx);
  dbg("set_client_window %p window=%p", (void *)self, (void *)window);
  if (self->client_window == window) return;
  g_clear_object(&self->client_window);
  if (window) self->client_window = g_object_ref(window);
}

static void maliit_get_preedit_string(GtkIMContext *ctx, gchar **str, PangoAttrList **attrs,
                                      gint *cursor_pos) {
  MaliitIMContext *self = MALIIT_IM_CONTEXT(ctx);
  const gchar *text = self->preedit ? self->preedit : "";
  if (str) *str = g_strdup(text);
  if (attrs) {
    *attrs = pango_attr_list_new();
    if (*text) {
      PangoAttribute *u = pango_attr_underline_new(PANGO_UNDERLINE_SINGLE);
      u->start_index = 0;
      u->end_index = G_MAXUINT;
      pango_attr_list_insert(*attrs, u);
    }
  }
  if (cursor_pos) *cursor_pos = self->preedit_cursor;
}

static gboolean maliit_filter_keypress(GtkIMContext *ctx, GdkEventKey *event) {
  return FALSE;
}

static void maliit_focus_in(GtkIMContext *ctx) {
  MaliitIMContext *self = MALIIT_IM_CONTEXT(ctx);
  dbg("focus_in %p", (void *)self);
  self->focused = TRUE;
  C.focus = self;
  cancel_hide();
  try_connect();
  activate_focus();
}

static void maliit_focus_out(GtkIMContext *ctx) {
  MaliitIMContext *self = MALIIT_IM_CONTEXT(ctx);
  dbg("focus_out %p", (void *)self);
  self->focused = FALSE;
  if (self->push_id) {
    g_source_remove(self->push_id);
    self->push_id = 0;
  }
  if (C.focus != self) return;
  clear_key_barrier();
  gboolean had = self->preedit && *self->preedit;
  if (had) {
    g_free(self->preedit);
    self->preedit = g_strdup("");
    server_call("reset", NULL, NULL);
  }
  send_state(self, FALSE, TRUE);
  C.focus = NULL;
  cancel_hide();
  C.hide_id = g_timeout_add(HIDE_DELAY_MS, hide_cb, NULL);
}

static void maliit_reset(GtkIMContext *ctx) {
  MaliitIMContext *self = MALIIT_IM_CONTEXT(ctx);
  dbg("reset %p preedit='%s' barrier=%d", (void *)self, self->preedit ? self->preedit : "", B.active);
  gchar *pending = NULL;
  if (self->preedit && *self->preedit) {
    pending = self->preedit;
    self->preedit = g_strdup("");
    self->preedit_cursor = 0;
  }
  /* Gecko resets the context when our synthesized key moved the selection; the server's state
     (e.g. the word it just reopened as preedit) must survive that. */
  gboolean caused_by_key = B.active && !pending;
  if (C.focus == self && C.conn && !caused_by_key) {
    if (pending) C.pending_resets++;
    server_call("reset", NULL, pending ? reset_done : NULL);
  }
  if (pending) {
    /* Keep what the user typed, as Qt's QInputMethod::commit() does. */
    g_signal_emit_by_name(self, "commit", pending);
    g_signal_emit_by_name(self, "preedit-changed");
    g_signal_emit_by_name(self, "preedit-end");
    g_free(pending);
  }
  /* not from inside Gecko's reset: the held calls call back into it */
  if (caused_by_key) g_idle_add(barrier_end_idle, NULL);
}

static void maliit_set_cursor_location(GtkIMContext *ctx, GdkRectangle *area) {
  schedule_push(MALIIT_IM_CONTEXT(ctx));
}

static void maliit_set_use_preedit(GtkIMContext *ctx, gboolean use) {}

static void maliit_set_surrounding(GtkIMContext *ctx, const gchar *text, gint len, gint cursor_index) {
  MaliitIMContext *self = MALIIT_IM_CONTEXT(ctx);
  g_free(self->surrounding);
  self->surrounding = len < 0 ? g_strdup(text) : g_strndup(text, len);
  self->surrounding_cursor = cursor_index;
}

static gboolean maliit_get_surrounding(GtkIMContext *ctx, gchar **text, gint *cursor_index) {
  MaliitIMContext *self = MALIIT_IM_CONTEXT(ctx);
  gboolean ret = FALSE;
  g_signal_emit_by_name(self, "retrieve-surrounding", &ret);
  if (!self->surrounding) return FALSE;
  *text = g_strdup(self->surrounding);
  *cursor_index = self->surrounding_cursor;
  return TRUE;
}

static void maliit_finalize(GObject *obj) {
  MaliitIMContext *self = MALIIT_IM_CONTEXT(obj);
  if (self->push_id) g_source_remove(self->push_id);
  if (C.focus == self) C.focus = NULL;
  g_clear_object(&self->client_window);
  g_free(self->preedit);
  g_free(self->surrounding);
  G_OBJECT_CLASS(maliit_im_context_parent_class)->finalize(obj);
}

static void maliit_im_context_class_init(MaliitIMContextClass *klass) {
  GtkIMContextClass *ic = GTK_IM_CONTEXT_CLASS(klass);
  G_OBJECT_CLASS(klass)->finalize = maliit_finalize;
  ic->set_client_window = maliit_set_client_window;
  ic->get_preedit_string = maliit_get_preedit_string;
  ic->filter_keypress = maliit_filter_keypress;
  ic->focus_in = maliit_focus_in;
  ic->focus_out = maliit_focus_out;
  ic->reset = maliit_reset;
  ic->set_cursor_location = maliit_set_cursor_location;
  ic->set_use_preedit = maliit_set_use_preedit;
  ic->set_surrounding = maliit_set_surrounding;
  ic->get_surrounding = maliit_get_surrounding;
}

static void maliit_im_context_class_finalize(MaliitIMContextClass *klass) {}

static void maliit_im_context_init(MaliitIMContext *self) {
  self->preedit = g_strdup("");
  dbg("context created %p", (void *)self);
}

/* ---------- module entry points ---------- */

static const GtkIMContextInfo info = {MALIIT_CONTEXT_ID, "Maliit (Sailfish OS keyboard)", "gtk30",
                                      "/usr/share/locale", ""};
static const GtkIMContextInfo *info_list[] = {&info};

G_MODULE_EXPORT void im_module_init(GTypeModule *module) {
  maliit_im_context_register_type(module);
}

G_MODULE_EXPORT void im_module_exit(void) {}

G_MODULE_EXPORT void im_module_list(const GtkIMContextInfo ***contexts, guint *n_contexts) {
  *contexts = info_list;
  *n_contexts = G_N_ELEMENTS(info_list);
}

G_MODULE_EXPORT GtkIMContext *im_module_create(const gchar *context_id) {
  if (context_id && !strcmp(context_id, MALIIT_CONTEXT_ID))
    return g_object_new(maliit_im_context_get_type(), NULL);
  return NULL;
}
