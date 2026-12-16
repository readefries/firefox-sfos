# sandbox

Changes
- security/sandbox/linux/SandboxFilter.cpp: glibc 2.41 defines MFD_HUGETLB but not MFD_HUGE_MASK/MFD_HUGE_SHIFT; split the guard so each is defined (from MAP_HUGE_*) independently. Landed upstream as bug 2104821 (9f010e194409), so it is no longer in patches/firefox.
- mozconfig-sfos: removed `--disable-sandbox` (full rebuild, built fine, no other compile errors).
- rpm/launcher.sh: removed MOZ_DISABLE_CONTENT_SANDBOX=1. No pref changes needed (default security.sandbox.content.level=6 on this build).

Phone: kernel 6.12.38-4k, CONFIG_SECCOMP_FILTER=y, CONFIG_USER_NS=y (max_user_namespaces 46475), so unprivileged userns work.

Verified (headless, ~/ffsfos-sandbox, MOZ_SANDBOX_LOGGING=1, marionette on 2899; notes/sandbox-marionette.py)
- mozISandboxSettings.effectiveContentSandboxLevel == 6 (pref 6).
- All content/tab, RDD and utility processes have Seccomp: 2, NoNewPrivs: 1 in /proc/<pid>/status; forkserver and parent have none (normal).
- Loaded local http page, example.org, en.wikipedia.org, mozilla.org: render, JS runs, network OK.
- No SIGSYS / "Unexpected syscall" / crashes in log. Only benign denials (readlink /var, /etc, open of missing zoneinfo files).
- No SandboxFilter syscall additions were needed.

Not verified
- Windowed (GL) run of the new build crashes in the parent (SEGV in libhybris linker q.so, after Renderer init) even with MOZ_DISABLE_CONTENT_SANDBOX=1; the previous ~/ffsfos build runs fine. Not isolated; the shared tree also contains other agents' uncommitted glxtest.cpp/nsWindow.cpp changes. Could be them, or --enable-sandbox in the parent. Needs a recheck on a clean shared build.
- Media playback (RDD) with real audio/video, WebGL, downloads, file:// not exercised.
