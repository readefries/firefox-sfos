/* Minimal GtkEntry test window: logs text changes and key events. */
#include <gtk/gtk.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static void changed(GtkEditable *e, gpointer d) {
  printf("TEXT: '%s' cursor=%d\n", gtk_entry_get_text(GTK_ENTRY(e)), gtk_editable_get_position(e));
  fflush(stdout);
}
static gboolean key(GtkWidget *w, GdkEventKey *ev, gpointer d) {
  printf("KEY %s keyval=0x%x send_event=%d hw=%u\n", ev->type == GDK_KEY_PRESS ? "press" : "release",
         ev->keyval, ev->send_event, ev->hardware_keycode);
  fflush(stdout);
  return FALSE;
}
static gboolean status(gpointer w) {
  printf("STATUS active=%d focus-in-entry\n", gtk_window_is_active(GTK_WINDOW(w)));
  fflush(stdout);
  return TRUE;
}
static GtkWidget *entry_w;
static GtkIMContext *mctx;
static void on_commit(GtkIMContext *c, const char *t, gpointer d) {
  gint pos = gtk_editable_get_position(GTK_EDITABLE(entry_w));
  gtk_editable_insert_text(GTK_EDITABLE(entry_w), t, -1, &pos);
  gtk_editable_set_position(GTK_EDITABLE(entry_w), pos);
  printf("COMMIT '%s'\n", t); fflush(stdout);
}
static void on_preedit(GtkIMContext *c, gpointer d) {
  char *s; gint cp;
  gtk_im_context_get_preedit_string(c, &s, NULL, &cp);
  printf("PREEDIT '%s' cursor=%d\n", s, cp); fflush(stdout);
  g_free(s);
}
static gboolean on_delete(GtkIMContext *c, gint off, gint n, gpointer d) {
  gint pos = gtk_editable_get_position(GTK_EDITABLE(entry_w));
  gtk_editable_delete_text(GTK_EDITABLE(entry_w), pos + off, pos + off + n);
  printf("DELETE off=%d n=%d\n", off, n); fflush(stdout);
  return TRUE;
}
static gboolean on_retrieve(GtkIMContext *c, gpointer d) {
  const char *t = gtk_entry_get_text(GTK_ENTRY(entry_w));
  gint pos = gtk_editable_get_position(GTK_EDITABLE(entry_w));
  gtk_im_context_set_surrounding(c, t, -1, g_utf8_offset_to_pointer(t, pos) - t);
  return TRUE;
}
static gboolean do_reset(gpointer d) {
  printf("RESET (preedit pending)\n"); fflush(stdout);
  gtk_im_context_reset(mctx);
  printf("FINAL TEXT '%s'\n", gtk_entry_get_text(GTK_ENTRY(entry_w))); fflush(stdout);
  return FALSE;
}
static gboolean quit(gpointer d) { gtk_main_quit(); return FALSE; }
int main(int argc, char **argv) {
  gtk_init(&argc, &argv);
  int secs = argc > 1 ? atoi(argv[1]) : 15;
  GtkWidget *win = gtk_window_new(GTK_WINDOW_TOPLEVEL);
  gtk_window_set_default_size(GTK_WINDOW(win), 400, 200);
  GtkWidget *entry = gtk_entry_new();
  gtk_container_add(GTK_CONTAINER(win), entry);
  g_signal_connect(entry, "changed", G_CALLBACK(changed), NULL);
  g_signal_connect(win, "key-press-event", G_CALLBACK(key), NULL);
  g_signal_connect(win, "key-release-event", G_CALLBACK(key), NULL);
  g_signal_connect(win, "destroy", G_CALLBACK(gtk_main_quit), NULL);
  if (argc > 2 && !strcmp(argv[2], "manual")) gtk_widget_set_can_focus(entry, FALSE);
  gtk_widget_show_all(win);
  if (!(argc > 2 && !strcmp(argv[2], "manual"))) gtk_widget_grab_focus(entry);
  entry_w = entry;
  if (argc > 2 && !strcmp(argv[2], "manual")) {
    mctx = gtk_im_multicontext_new();
    gtk_im_context_set_client_window(mctx, gtk_widget_get_window(win));
    g_signal_connect(mctx, "commit", G_CALLBACK(on_commit), NULL);
    g_signal_connect(mctx, "preedit-changed", G_CALLBACK(on_preedit), NULL);
    g_signal_connect(mctx, "delete-surrounding", G_CALLBACK(on_delete), NULL);
    g_signal_connect(mctx, "retrieve-surrounding", G_CALLBACK(on_retrieve), NULL);
    gtk_im_context_focus_in(mctx);
    g_timeout_add_seconds(12, do_reset, NULL);
    printf("MANUAL ctx focus_in\n"); fflush(stdout);
  }
  g_timeout_add_seconds(2, status, win);
  g_timeout_add_seconds(secs, quit, NULL);
  gtk_main();
  return 0;
}
