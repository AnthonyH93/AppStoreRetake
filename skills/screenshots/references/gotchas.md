# Gotchas

Everything below was hit for real on HexaCalc (UIKit) and Go Cycling (SwiftUI, Core Data, MapKit),
Xcode 26.6, iOS 26.5 simulators.

## Writing the tests

- **Taps occasionally get dropped**, especially just after launch. Assert the content that matters
  (the typed value, the selected tab, the sheet's title) before `capture()`, and retry typed input;
  otherwise a wrong value ends up in the set silently (seen: 2,967 captured instead of 371,607).
- Taps made while a list is still re-rendering (seeded data merging in) can be swallowed without
  presenting anything. For buttons that open sheets, tap again until the sheet's title appears.
- A SwiftUI `Toggle` with a label is an outer switch (the whole row) around the real control.
  Tapping the outer element's centre hits the label and doesn't toggle: tap `row.switches.firstMatch`.
- Text that appears twice on screen (a section header and a card title) makes a tap ambiguous. Add
  an `accessibilityIdentifier` and query `app.descendants(matching: .any)[id].firstMatch`.
- Several elements can share a label (Safari has more than one "Address" field). Queries without
  `.firstMatch` then fail with "multiple matching elements".
- UI test targets often support older iOS versions than the simulator runs; newer XCUITest APIs
  (`XCUIDevice.shared.location` needs iOS 16.4) need `#available` checks to compile.
- `XCUIDevice.shared.appearance = .dark` logged success but the app still drew light. Force the
  colour scheme from screenshot mode instead (`-ScreenshotAppearance dark`).
- System services start slowly on a freshly erased simulator: the HealthKit access sheet sometimes
  didn't appear for the first request. Tests that trigger a system sheet should retry the trigger.
- iOS fades the home indicator out after a moment without touches; a 1 s settle caught it in some
  runs and not others. Settle about 3 s before capturing.
- Auto-dismissing UI (toasts, "Copied" alerts) races the screenshot: hold it on screen in screenshot
  mode rather than tuning sleeps.
- When a test fails, the result bundle has an "App UI hierarchy" text attachment: the accessibility
  tree at the moment of failure. Read it before guessing at fixes.
- Follow the project's own UI test conventions (a required launch helper in CLAUDE.md, say).

## App-side state

- Launch argument values arrive as **strings**: `UserDefaults.object(forKey:) as? Int` is always nil.
  Use `integer(forKey:)`, `bool(forKey:)`, `string(forKey:)`. (Every themed HexaCalc shot came out
  green until this was fixed.)
- Preferences in UserDefaults, including SwiftUI `@AppStorage` (a remembered chart period, a picker
  choice), can be set straight from the test with `-key value` launch arguments, no app code needed.
  Pin every remembered choice a screen shows.
- When screenshot mode writes a preference, use the app's real defaults for everything it isn't
  asked to change (HexaCalc's default tab is 3 = Off, not 0).
- One-off launch migrations can overwrite seeded state (HexaCalc reset the colour once preferences
  existed). Mark them done in screenshot mode.
- Data placed relative to "now" changes daily (dates, "past 7 days", percentage changes). The
  simulator clock can't be frozen, so say which screens will vary; make comparisons robust.
- Synthetic routes drawn as smooth loops ignore geography (a Go Cycling loop crossed a harbour).
  Prefer recorded routes for anything shown on a map.

## Capture environment

- xcodebuild runs UI tests **in parallel on simulator clones** by default; clones lose the status
  bar override and boot slowly (the first run stalled for 10+ minutes). Pass
  `-parallel-testing-enabled NO` (`capture.py` does).
- Environment variables reach the test runner only with a `TEST_RUNNER_` prefix.
- Gitignored files the build needs (analytics or API key `.xcconfig`s) are missing in fresh
  worktrees and CI: `placeholderFiles` creates empty ones, which also keeps runs out of analytics.
- `simctl privacy grant` only sticks once the app is installed (`capture.py` installs first).
- Simulators follow the Mac's region (dates, units, web content). Set `locale`.
- iPadOS remembers window arrangements and Safari keeps its tabs; erasing before each run avoids it.
- `batteryState charged` draws a green battery with a bolt; use a full, unplugged battery.
- Projects without a shared scheme still work: xcodebuild auto-creates one per app target, and its
  test action includes the UI test target.
- Old-format projects (no synchronized folders) need new files added to `project.pbxproj`; the
  `xcodeproj` gem works but rewrites Swift package comments. Restore them so the diff is additions.
- Web pages in a shot should be stable: apple.com changes daily and shows a region banner outside
  the US (by IP address, so the simulator locale doesn't help).

## Output and verification

- **Landscape captures come back sideways** (the portrait framebuffer); `capture.py` rotates them by
  the scenario's `orientation` (default: the device's), which must match what the test sets.
- **Orientation can change within one device's set.** HexaCalc's iPad set is landscape except its
  first image, three portrait iPads side by side; the first recipe shot all of them landscape. Read
  each device frame's shape, not just the first image's.
- App Store Connect **rejects images with an alpha channel**; `capture.py` converts to RGB.
- To check runs are repeatable, keep a previous `output/` and diff the PNGs: on erased simulators,
  unchanged scenarios should be pixel-identical (11 of 13, then 12 of 13 once two real bugs were
  fixed). iOS 26 Liquid Glass bars blur the content behind them slightly differently run to run
  (0.3% of pixels, invisible), so allow a small tolerance.
- Screenshot runs exercise the app the way users do and **find real bugs** (Go Cycling: the first tap
  on Edit opened the filter sheet; HexaCalc: iPad window controls covered a button). Report them.
  Don't fix app behaviour on the screenshot branch unasked; work around blockers in the test the way
  a user would, and note it.
