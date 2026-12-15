# harmattan-black

Black background (`#000000`) and white text (`#ffffff`) for Nokia's own
MeeGo Touch apps on the N9/N950 (MeeGo Harmattan): Calendar, Phone, Clock,
Contacts, Settings, Mail, Messaging, Notes, Calculator, Documents, Search,
Accounts, User guide, the browser's chrome and a few more. Third-party and
QML apps, your own apps included, keep their look.

## How it works

MeeGo Touch loads an application's stylesheet,
`meegotouch/<app>/style/<app>.css`, from every level of the theme
inheritance chain and appends it after all library stylesheets, so its
rules win for that application only (see `MAssemblyPrivate::loadStylesheets`
and `MTheme::style` in libmeegotouch).

`schwarz.py` builds the theme **Blanco schwarz** (inherits blanco) on the
phone itself from the installed stylesheets, so nothing of Nokia's theme is
redistributed. For each Nokia app it writes a stylesheet that repeats every
library and app rule that sets a light background, dark text or a light
background image, with

* light backgrounds and `COLOR_BACKGROUND` → `#000000`
* text colours (`COLOR_FOREGROUND`, secondary and grey literals) → `#ffffff`;
  placeholder and disabled text keep their grey
* background images that have an `-inverted` twin in the theme → the twin
  (buttons, text fields, group headers …)
* file-local `@const` values (e.g. the calendar's grey shades) are resolved
  first, then mapped the same way

* light images without such a twin that sit behind now-white text (your own
  message bubbles) are written as darker copies with PySide (RGB x 0.22)

Coloured accents, warnings and links stay as they are.

## Install

    dpkg -i harmattan-black_<version>_all.deb

The package runs `schwarz.py` once; then pick **Blanco schwarz** in
Settings → Look and feel → Theme (or
`gconftool-2 -s /meegotouch/theme/name -t string blanco-schwarz`).
Removing the package switches back to blanco and deletes the theme.

Not covered: Nokia's QML apps (Maps, Drive, Store, Twitter, Facebook,
Compass) decide light/dark in their own code; web pages and HTML mail.

## Build

    tools/build.sh      # build/harmattan-black_<version>_all.deb

Off the phone, `THEMES=<copy of /usr/share/themes> IMAGES=<list of image
names> python3 schwarz.py --out <dir>` runs the generator for testing.
