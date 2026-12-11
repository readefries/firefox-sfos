#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdio.h>
#include <execinfo.h>
#include <signal.h>
#include <unistd.h>
#include <string.h>
#include <ucontext.h>
#include <fcntl.h>
#include <stdlib.h>
static void h(int s, siginfo_t *i, void *c) {
  ucontext_t* uc = c; char buf[300];
  snprintf(buf, sizeof buf, "SIG %d addr %p pc %llx lr %llx sp %llx fp %llx x0 %llx x1 %llx\n", s, i->si_addr, uc->uc_mcontext.pc, uc->uc_mcontext.regs[30], uc->uc_mcontext.sp, uc->uc_mcontext.regs[29], uc->uc_mcontext.regs[0], uc->uc_mcontext.regs[1]);
  write(2, buf, strlen(buf));
  { void** fp = (void**)uc->uc_mcontext.regs[29]; for (int d = 0; d < 12 && fp; d++) { snprintf(buf, sizeof buf, " fpret %p\n", fp[1]); write(2, buf, strlen(buf)); if (fp[0] <= (void*)fp) break; fp = fp[0]; } }
  { int fd = open("/proc/self/maps", O_RDONLY); static char mb[65536]; ssize_t n; while (fd >= 0 && (n = read(fd, mb, sizeof mb)) > 0) write(2, mb, n); }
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
