#define _GNU_SOURCE
#include <dlfcn.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <wayland-client.h>

static void* thr(void* a) {
  struct wl_display* wd = wl_display_connect(NULL);
  void* h = dlopen("libEGL.so.1", RTLD_LAZY | RTLD_LOCAL);
  printf("dlopen %p\n", h); fflush(stdout);
  void* (*gd)(void*) = dlsym(h, "eglGetDisplay");
  int (*ini)(void*, int*, int*) = dlsym(h, "eglInitialize");
  void* d = gd(wd);
  int ma, mi;
  printf("display %p\n", d); fflush(stdout);
  int r = ini(d, &ma, &mi);
  printf("init %d %d.%d\n", r, ma, mi); fflush(stdout);
  return 0;
}
int main(void) {
  if (getenv("MAINLOAD")) { void* h = dlopen("libEGL.so.1", RTLD_LAZY | RTLD_LOCAL); printf("main preload %p\n", h); }
  pthread_t t; pthread_create(&t, 0, thr, 0); pthread_join(t, 0);
  return 0;
}
