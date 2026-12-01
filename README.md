# AppStoreRetake

**Retake your iOS App Store screenshots: point Claude at your app and get your current set back,
regenerated from real simulators.**

A [Claude Code](https://code.claude.com) skill for iOS and iPadOS apps. It starts from the
screenshots already on your App Store listing, works out which screen and state each one shows, and
rebuilds them on real simulators (6.9" iPhone and 13" iPad) with the same colours, the same data and
the same numbers. The first run instruments your app and writes a replay config; every later run is
one command.

Most screenshot tools start from a blank page. This one starts from what you ship, and it handles the
part that usually breaks: screens that need a populated app (history, charts, a workout in
progress) seeded the same way on every run.

![Two live Go Cycling App Store screenshots, each beside its retake: the ride in progress and the ride detail, with the same distances, times and speeds](docs/images/go-cycling-retake.jpg)

## Before you install

- **Made for apps already on the App Store.** It starts from your live listing. A new app can still
  use it: describe the screens you want, and it builds the same kind of recipe, just without a live
  set to match against.
- **The first run is a working session.** Claude reads your code, confirms the list of screens with
  you, instruments the app on a branch, and iterates until every screen matches. Expect at least an
  hour, and longer for an app with a lot of seeded state.
- **Every later run is one command**, about 20 to 25 minutes for both devices (they run in
  parallel).
- **Devices:** the 6.9" iPhone and 13" iPad sizes App Store Connect asks for, in one language.
- **What it changes in your app:** a debug-only screenshot mode and UI tests, on a branch you review.
  Release builds are untouched, and the skill proves it.

## What it does

1. **Reads your live set.** Downloads the screenshots from your App Store listing and finds every
   device screen inside the marketing images (captions, frames, several devices per image, screens
   running across two images).
2. **Inventories the screens.** Screen, tab, colour theme, light or dark, orientation, overlays, and
   every number shown, per screenshot. You confirm the list.
3. **Instruments your app, debug builds only.** A `ScreenshotMode` file turns launch arguments into
   app state (preferences, a seeded in-memory database, a recorded route replayed through your own
   location code), plus a UI test per screen.
4. **Captures on clean simulators.** Erased simulators, fixed status bar (9:41, full bars), a fixed
   language and region, one build, devices in parallel. Landscape captures are turned upright, alpha is stripped,
   and every image is checked against App Store Connect's accepted sizes.
5. **Compares.** Each live screenshot is laid next to the new captures that feed it, so differences
   are easy to spot and fix.
6. **Proves nothing ships.** Builds your Release configuration and searches the binary to confirm no
   screenshot code, launch arguments or identifiers made it in.

Every image is a real capture of your real app. Seeded data is fine (your app renders it); faked
pixels are not.

## Install

As a plugin (the repository is its own marketplace):

```
/plugin marketplace add AnthonyH93/AppStoreRetake
/plugin install app-store-retake@app-store-retake
```

Or as a personal skill:

```bash
git clone https://github.com/AnthonyH93/AppStoreRetake.git
ln -s "$PWD/AppStoreRetake/skills/screenshots" ~/.claude/skills/app-store-retake
```

## Use

In your app's repository, start Claude Code and ask it to regenerate your App Store screenshots, or
run the skill directly: `/app-store-retake:screenshots` (plugin) or `/app-store-retake` (personal
skill).

The skill works in three modes:

- **Create the recipe (first run).** Claude reads your live set and your code, confirms the list of
  screens with you, then on a new branch adds the debug-only screenshot mode and a UI test per
  screen, captures, compares against the live set and iterates until every screen matches: same
  screens, colours, data and numbers. The result is a **recipe** committed to your app:
  `AppStoreScreenshots/screenshots.json`, `ScreenshotTests.swift` and `ScreenshotMode.swift`.
- **Replay (every release after that).** The recipe runs exactly as it is: the same screens in the
  same states with the same data, on whatever your app looks like now. Differences from your last
  set are the point; Claude reports what looks new rather than "fixing" it, and only repairs a step
  if a change in your app stopped it reaching its screen.
- **Update the recipe.** When you redesign your App Store set yourself and upload it, ask Claude to
  update the recipe: it reads the new live set, keeps the screens that didn't change, and rebuilds
  the ones that did.
- **New app, no listing yet.** Describe the screens you want (or let Claude propose them from your
  app), confirm the list, and it builds the same recipe without a live set to match. Once you've
  uploaded your first set, update the recipe from it.

A replay without Claude is two commands from the repository root:

```bash
python3 path/to/AppStoreRetake/skills/screenshots/scripts/capture.py AppStoreScreenshots/screenshots.json --parallel
python3 path/to/AppStoreRetake/skills/screenshots/scripts/compare.py AppStoreScreenshots/screenshots.json
```

## Requirements

- macOS with Xcode and iOS simulators (developed with Xcode 26.6 and iOS 26.5 simulators)
- Python 3 with [Pillow](https://pypi.org/project/Pillow/) (`python3 -m pip install Pillow`)
- An app with a UI test target
- A live App Store listing to start from, or your current screenshots placed in
  `AppStoreScreenshots/reference/<device>/NN.png`, or (for a new app) a description of the screens
  you want
- For Xcode projects without synchronized folders: the `xcodeproj` Ruby gem, to add files to the
  project

## What it adds to your app

All of it is debug-only. Release builds compile exactly the code they did before, and the skill
checks this by building Release and searching the binary.

| Added | Purpose |
|---|---|
| `ScreenshotMode.swift` (app target, `#if DEBUG`) | Turns launch arguments into app state: preferences, seeded data, frozen timers, held alerts |
| A few `#if DEBUG` hooks in existing files | Call screenshot mode at launch and where state is read |
| `ScreenshotTests.swift` (UI test target) | One test per screen; skipped in normal test runs |
| `AppStoreScreenshots/screenshots.json` | The replay config: devices, locale, scenarios, which live image each feeds |

## Where things go

```
<app repo>/AppStoreScreenshots/
├── screenshots.json                     committed: the replay config
├── .gitignore                           committed: ignores everything below
├── output/<device>/NN-<scenario>.png    the regenerated screens
├── output/compare/<device>-NN.png       each live image beside the new captures
├── reference/<device>/NN.png            the live App Store set
├── .build/                              build products
└── .runs/<timestamp>/                   logs, result bundles, fixtures
```

The capture script keeps everything but the config gitignored. Output files are numbered in your set's
order, ready to drop into whatever tool you use for captions and frames.

## Case studies

Built and tested against two apps with very different needs:

- **[HexaCalc](https://apps.apple.com/app/hexacalc/id1529225315)** (UIKit calculator): 28 screens,
  13 iPhone and 15 iPad in landscape, including six colour themes, calculation history, clipboard
  alerts, and iPad Slide Over and side-by-side windows next to Safari, driven through the iPadOS 26
  window controls. Repeated runs on erased simulators came out pixel-identical, apart from
  a few blurred pixels under the Liquid Glass tab bar.

  ![HexaCalc's "Fully customizable" App Store screenshot beside the six themed screens retaken for it](docs/images/hexacalc-retake.jpg)

- **[Go Cycling](https://apps.apple.com/app/go-cycling/id1565861313)** (SwiftUI, Core Data,
  CloudKit, MapKit): 28 screens, including two years of seeded ride history for the statistics, and
  a ride in progress replayed from Apple's simulated "City Bicycle Ride" through the app's own
  location pipeline. The skill matched the live set's numbers exactly (2.09 km at 00:05:18 in
  progress; a 2.49 km ride in 6m 12s at 24.05 km/h, top speed 40.82 km/h) by finding where on
  Apple's route each live screenshot was taken.

## Status

Version 0.1.0, built and tested on the two apps above with Xcode 26.6 and iOS 26.5 simulators.
Reports from apps built differently are the most useful thing right now: SwiftData, The Composable
Architecture, CocoaPods or other workspaces, several app targets, localized apps, or anything that
didn't work. Please [open an issue](../../issues/new/choose); the template asks for the details that
help.

## Limitations

- iOS and iPadOS apps only; Mac App Store, watchOS and tvOS apps aren't covered.
- Screens built from data relative to today (dates, "past 7 days") change from day to day; the skill
  makes comparisons point the same way and says which screens will vary.
- iOS 26's Liquid Glass bars can blur the content behind them slightly differently between runs
  (a fraction of a percent of pixels, not visible).
- Safari opened from another app keeps a "◀ App" back link in its status bar in multitasking shots.
- One language per run. If you'd like every localization captured in one go, please
  [open an issue](../../issues/new/choose).

## License

[MIT](LICENSE)
