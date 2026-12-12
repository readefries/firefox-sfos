// Reduced from security/sandbox/linux/SandboxFilter.cpp (BASE): same includes,
// same guard. GUARD_FIXED=1 selects the patched guard. SandboxFilter.cpp is
// built in a unified TU (Unified_cpp_sandbox_linux2.cpp) where an earlier
// source already pulled in <sys/mman.h>; UNIFIED=1 mimics that, which makes
// glibc define MFD_HUGETLB (but not MFD_HUGE_MASK) before the guard.
#ifdef UNIFIED
#  include <sys/mman.h>
#endif
#include <linux/memfd.h>
#include <linux/mman.h>
#include <sys/mman.h>

#ifndef GUARD_FIXED
#  ifndef MFD_HUGETLB
#    define MFD_HUGETLB 4U
#    define MFD_HUGE_MASK MAP_HUGE_MASK
#    define MFD_HUGE_SHIFT MAP_HUGE_SHIFT
#  else
static_assert(MFD_HUGE_MASK == MAP_HUGE_MASK);
static_assert(MFD_HUGE_SHIFT == MAP_HUGE_SHIFT);
#  endif
#else
#  ifndef MFD_HUGETLB
#    define MFD_HUGETLB 4U
#  endif
#  ifndef MFD_HUGE_MASK
#    define MFD_HUGE_MASK MAP_HUGE_MASK
#    define MFD_HUGE_SHIFT MAP_HUGE_SHIFT
#  else
static_assert(MFD_HUGE_MASK == MAP_HUGE_MASK);
static_assert(MFD_HUGE_SHIFT == MAP_HUGE_SHIFT);
#  endif
#endif

int main() { return MFD_HUGE_MASK == 0; }
