#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <wayland-client.h>
#include <wayland-egl.h>
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES2/gl2.h>

static struct wl_compositor* comp;
static void reg(void* d, struct wl_registry* r, uint32_t id, const char* i, uint32_t v) {
  if (!strcmp(i, "wl_compositor")) comp = wl_registry_bind(r, id, &wl_compositor_interface, v > 3 ? 3 : v);
}
static void regrm(void* d, struct wl_registry* r, uint32_t id) {}
static const struct wl_registry_listener rl = {reg, regrm};

static double now(void) {
  struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t);
  return t.tv_sec * 1000.0 + t.tv_nsec / 1e6;
}

static int g_argc; static char** g_argv;
static int real_main(int argc, char** argv) {
  int es = argc > 1 ? atoi(argv[1]) : 3;
  int usePlat = argc > 2 ? atoi(argv[2]) : 0;
  struct wl_display* wd = wl_display_connect(NULL);
  if (!wd) { puts("no wl display"); return 1; }
  struct wl_registry* r = wl_display_get_registry(wd);
  wl_registry_add_listener(r, &rl, NULL);
  wl_display_roundtrip(wd);
  struct wl_surface* s = wl_compositor_create_surface(comp);
  struct wl_egl_window* w = wl_egl_window_create(s, 256, 256);
  printf("egl_window %p\n", (void*)w); fflush(stdout);

  const char* ce = eglQueryString(EGL_NO_DISPLAY, EGL_EXTENSIONS);
  printf("client exts: %s\n", ce ? ce : "(null)");
  EGLDisplay d = EGL_NO_DISPLAY;
  if (usePlat) {
    PFNEGLGETPLATFORMDISPLAYEXTPROC gpd = (PFNEGLGETPLATFORMDISPLAYEXTPROC)eglGetProcAddress("eglGetPlatformDisplayEXT");
    printf("eglGetPlatformDisplayEXT %p\n", (void*)gpd);
    if (gpd) d = gpd(EGL_PLATFORM_WAYLAND_EXT, wd, NULL);
  } else d = eglGetDisplay((EGLNativeDisplayType)wd);
  printf("display %p\n", d); fflush(stdout);
  EGLint ma, mi;
  if (!eglInitialize(d, &ma, &mi)) { printf("init fail %x\n", eglGetError()); return 1; }
  printf("EGL %d.%d vendor %s ver %s\nexts: %s\n", ma, mi, eglQueryString(d, EGL_VENDOR), eglQueryString(d, EGL_VERSION), eglQueryString(d, EGL_EXTENSIONS));
  fflush(stdout);
  eglBindAPI(EGL_OPENGL_ES_API);
  EGLint ca[] = {EGL_SURFACE_TYPE, EGL_WINDOW_BIT, EGL_RENDERABLE_TYPE, EGL_OPENGL_ES2_BIT, EGL_RED_SIZE, 8, EGL_GREEN_SIZE, 8, EGL_BLUE_SIZE, 8, EGL_ALPHA_SIZE, 8, EGL_NONE};
  EGLConfig cfgs[64]; EGLint n = 0;
  if (!eglChooseConfig(d, ca, cfgs, 64, &n)) { puts("choose fail"); return 1; }
  printf("%d configs\n", n);
  for (int i = 0; i < n && i < 6; i++) {
    EGLint id, st, nid, depth, sten, samp;
    eglGetConfigAttrib(d, cfgs[i], EGL_CONFIG_ID, &id);
    eglGetConfigAttrib(d, cfgs[i], EGL_SURFACE_TYPE, &st);
    eglGetConfigAttrib(d, cfgs[i], EGL_NATIVE_VISUAL_ID, &nid);
    eglGetConfigAttrib(d, cfgs[i], EGL_DEPTH_SIZE, &depth);
    eglGetConfigAttrib(d, cfgs[i], EGL_STENCIL_SIZE, &sten);
    eglGetConfigAttrib(d, cfgs[i], EGL_SAMPLES, &samp);
    printf(" cfg id %d surf %x visual %x depth %d stencil %d samples %d\n", id, st, nid, depth, sten, samp);
  }
  fflush(stdout);
  EGLint xa[] = {EGL_CONTEXT_CLIENT_VERSION, es, EGL_NONE};
  EGLContext c = eglCreateContext(d, cfgs[0], EGL_NO_CONTEXT, xa);
  printf("ctx %p err %x\n", c, eglGetError()); fflush(stdout);
  EGLSurface sf = eglCreateWindowSurface(d, cfgs[0], (EGLNativeWindowType)w, NULL);
  printf("surf %p err %x\n", sf, eglGetError()); fflush(stdout);
  if (!eglMakeCurrent(d, sf, sf, c)) { printf("mc fail %x\n", eglGetError()); return 1; }
  printf("GL %s | %s | %s\n", glGetString(GL_VENDOR), glGetString(GL_RENDERER), glGetString(GL_VERSION));
  printf("GL exts: %s\n", glGetString(GL_EXTENSIONS)); fflush(stdout);
  eglSwapInterval(d, 0);
  double t0 = now();
  for (int i = 0; i < 60; i++) {
    glClearColor(i / 60.f, 0.2f, 0.5f, 1); glClear(GL_COLOR_BUFFER_BIT);
    eglSwapBuffers(d, sf);
  }
  printf("60 swaps: %.1f ms\n", now() - t0);
  fflush(stdout);
  eglMakeCurrent(d, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT);
  eglDestroySurface(d, sf);
  eglDestroyContext(d, c);
  puts("done");
  return 0;
}

#include <pthread.h>
static void* thr(void* a) { *(int*)a = real_main(g_argc, g_argv); return 0; }
int main(int argc, char** argv) {
  g_argc = argc; g_argv = argv;
  if (getenv("THREAD")) { pthread_t t; int r; pthread_create(&t, 0, thr, &r); pthread_join(t, 0); return r; }
  return real_main(argc, argv);
}
