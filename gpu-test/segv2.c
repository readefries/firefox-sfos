#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <signal.h>
#include <unistd.h>
#include <string.h>
#include <ucontext.h>
#include <fcntl.h>
#include <execinfo.h>
#include <sys/syscall.h>

static void h(int s, siginfo_t* i, void* c) {
  ucontext_t* uc = c;
  char buf[256];
  snprintf(buf, sizeof buf, "SIG %d addr %p pc %llx lr %llx sp %llx fp %llx x0 %llx x1 %llx tid %ld\n", s, i->si_addr,
           uc->uc_mcontext.pc, uc->uc_mcontext.regs[30], uc->uc_mcontext.sp, uc->uc_mcontext.regs[29],
           uc->uc_mcontext.regs[0], uc->uc_mcontext.regs[1], syscall(SYS_gettid));
  write(2, buf, strlen(buf));
  void* fp = (void*)uc->uc_mcontext.regs[29];
  for (int d = 0; d < 20 && fp; d++) {
    void** p = fp;
    snprintf(buf, sizeof buf, " fp-frame %d ret %p\n", d, p[1]);
    write(2, buf, strlen(buf));
    if (p[0] <= fp) break;
    fp = p[0];
  }
  int fd = open("/proc/self/maps", O_RDONLY);
  static char mb[65536];
  ssize_t n = fd >= 0 ? read(fd, mb, sizeof mb - 1) : 0;
  if (n > 0) write(2, mb, n);
  _exit(139);
}
__attribute__((constructor)) static void init(void) {
  struct sigaction a;
  memset(&a, 0, sizeof a);
  a.sa_sigaction = h;
  a.sa_flags = SA_SIGINFO | SA_ONSTACK;
  sigaction(SIGSEGV, &a, 0);
  sigaction(SIGBUS, &a, 0);
}
