# fenix-aboutpages

Narrow-width (<=480px) CSS for about pages, desktop unaffected. Verified headless on the phone
(own install ~/ffsfos-aboutpages, omni.ja patched via notes/aboutpages/redeploy.sh which needs omni_dev.ja/omni_toolkit.ja
copied from notes/mobileui; window.resizeTo(361,795), Marionette on 2838; scripts measure.py/rects.py/over.py, screenshots s_*.png).

## Changes
- browser/themes/shared/preferences/preferences.css: `#categories` `--page-nav-margin-inline-start` -> xsmall,
  `.main-content` padding-inline -> small. Content column 254 -> 298px wide; icon nav stays at left (x4, 44px).
- toolkit/mozapps/extensions/content/aboutaddons.css (existing 480px block): `--sidebar-width` 72 -> 48px and nav
  margin -> xsmall. #main 274 -> 298px wide.
- browser/components/aboutlogins/content/aboutLogins.css: single-column grid (header / list 40% / detail).
- .../components/login-item.css: container padding and wrapping header (Edit/Remove were clipped).

## Verified
scrollWidth == innerWidth (361) on about:preferences (several categories), about:addons (extension/theme/plugin/discover),
about:downloads, about:config (warning page), about:privatebrowsing, about:logins (with a login in my throwaway profile).
No element extends past the viewport (shadow DOM walked).

## Not done / caveats
- about:logins stacks list+detail, no back navigation. about:config table after accepting the warning not checked.
- Nav buttons ~44px tall; other tap targets untouched. Add-ons list with installed add-ons, preferences dialogs not checked.
- No full build/package (omni.ja patched by hand); `./mach format` not run.
