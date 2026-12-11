#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdio.h>
#include <execinfo.h>
#include <signal.h>
#include <unistd.h>
#include <string.h>
static void h(int s, siginfo_t *i, void *c) {
  void *b[64]; int n = backtrace(b, 64);
  const char m[] = "SEGV backtrace:\n"; write(2, m, sizeof m - 1);
  backtrace_symbols_fd(b, n, 2);
  const char **r = dlsym(RTLD_DEFAULT, "gMozCrashReason"); if (r && *r) { write(2, "REASON: ", 8); write(2, *r, strlen(*r)); write(2, "\n", 1); }
  _exit(139);
}
__attribute__((constructor)) static void init(void) {
  struct sigaction a; memset(&a, 0, sizeof a);
  a.sa_sigaction = h; a.sa_flags = SA_SIGINFO | SA_ONSTACK;
  sigaction(SIGSEGV, &a, 0); sigaction(SIGBUS, &a, 0); sigaction(SIGABRT, &a, 0);
}
