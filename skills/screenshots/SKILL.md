---
description: Retake an iOS or iPadOS app's existing App Store screenshot set from real simulators. Use when the user wants to redo, refresh, update or regenerate their App Store screenshots for an Xcode project, or capture the screens behind their marketing screenshots on the current 6.9" iPhone and 13" iPad sizes. Starts from the live App Store listing, works out which screens and states the current set shows, seeds app state with DEBUG-only launch arguments, captures with XCUITest, and saves a recipe (screenshots.json, UI tests and a debug-only screenshot mode, committed to the app) so every later run replays the same screens on the current app in one command.
---

# AppStoreRetake: retake your iOS App Store screenshots

Rebuild the raw device screens behind an iOS or iPadOS app's App Store screenshots, on real
simulators, the same way every run.

## The recipe

The first run turns the live App Store set into a **recipe**, committed to the app's repo:

- `AppStoreScreenshots/screenshots.json`: which screens, on which devices, in which order
- `ScreenshotTests.swift` (UI test target): the steps that reach each screen
- `ScreenshotMode.swift` (app target, `#if DEBUG`): the exact state each screen starts from (colours,
  seeded data, recorded routes, held alerts), set by launch arguments

Replaying the recipe produces the same set of screens every time. The app keeps changing between
releases, so the pixels change (that is the point of retaking them), but **which screens, in which
states, with which data, never changes on a replay**. The recipe only changes when the user changes
their App Store set: they design the new screenshots themselves and upload them, then ask for the
recipe to be updated from the new live set.

## Principles

- **Every image is a real capture of the real app in a simulator.** Never draw, composite or mock up
  a screen. Seeded data is fine (the app still renders it), faked pixels are not.
- **State comes from DEBUG-only launch arguments, not from tapping through Settings.** A
  `ScreenshotMode` hook in the app reads launch arguments and writes the persisted state before
  anything reads it. UI tests only make short on-screen interactions (type a value, open a sheet,
  trigger an alert) and then capture. This is what makes runs identical.
- **Nothing changes in release builds.** All app-side code is inside `#if DEBUG`, including
  accessibility identifiers added for the tests (a modifier chain can hold `#if DEBUG` blocks),
  and hooks wrap only the new lines so release compiles exactly the original code. Verify it
  (Step 6): build the Release configuration and search the binary for the screenshot names.
- **The live App Store set defines the recipe.** When creating or updating it, match the live set;
  if a screen has changed or gone since, say so and propose the nearest current equivalent rather than
  silently dropping it. When replaying, the recipe defines the screens and the live set is only a
  reference for spotting what's new.
- **System-level shots are usually scriptable.** XCUITest can drive Safari, SpringBoard and iPad window
  controls (see `references/ipad-multitasking.md`). Only fall back to "capture by hand" after trying.

## Choose the mode

- **Replay** (the normal case): `AppStoreScreenshots/screenshots.json` exists and the user just wants
  new screenshots. Never add, drop or redesign screens in this mode.
- **Create the recipe**: there is no `screenshots.json` yet. Build it from the live set.
- **Update the recipe**: only when the user says their App Store set has changed (new or different
  screenshots uploaded) or asks to change which screens the recipe captures.
- **New app, no listing yet**: there is no live set to start from. Build the recipe from a list of
  screens instead (see "New app, no listing yet").

If it isn't clear whether the user wants a replay or a recipe change, ask.

## Replay

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/capture.py AppStoreScreenshots/screenshots.json --parallel
python3 ${CLAUDE_SKILL_DIR}/scripts/compare.py AppStoreScreenshots/screenshots.json
```

`--devices` and `--only` limit a run; `--skip-build` reuses the last build; `--parallel` runs every
device at once (each has its own simulator), roughly halving a two-device run. `reference/` is
gitignored, so on a fresh checkout `compare.py` first downloads the live set from the config's
`appStoreId`.

Then:

1. **Every scenario captured** at an accepted size: nothing more to do for it. Differences from the
   live image in `output/compare/` are expected, because the app has changed since the live set was
   made. Don't "fix" them; summarize what looks new (new buttons, changed layouts) for the user.
2. **A scenario failed** (its test failed or didn't attach): the recipe's *steps* no longer reach the
   screen, usually because navigation or a label changed. Read the failure's "App UI hierarchy"
   attachment, then repair the steps (or the seeding) so they reach **the same screen in the same
   state** as before. Never change what the screenshot shows. If the screen no longer exists in the
   app, stop and ask the user; that's a recipe change.
3. **A capture shows something wrong** that isn't an app change (a dropped tap left a wrong value, a
   sheet didn't open, an alert covers the screen): fix the step so the screen matches what the recipe
   intends, and re-run that scenario with `--only`.
4. Commit only repairs to the recipe, on a branch, and only if the user agrees. The screenshots
   themselves live in the gitignored `output/`.
5. Report as in Step 7.

## Create the recipe (first run)

This mode matches the live set exactly: every screen, colour, piece of data and number.

### Step 1: Get the live reference set

Find the App Store ID (an `apps.apple.com/.../id123456789` link in the README, or ask), then:

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/fetch_app_store_screenshots.py <APP_ID> AppStoreScreenshots/reference
python3 ${CLAUDE_SKILL_DIR}/scripts/contact_sheet.py /tmp/live-iphone.png 9 AppStoreScreenshots/reference/iphone/*.png
```

Look at each set as a contact sheet, then at individual images for detail. Old screenshot folders in
the repo are rarely what's on the store; prefer the live set.

### Step 2: Inventory the screens

The store images are usually marketing composites: captions, backgrounds, device frames, several
devices per image, frames cropped at the edges or running across two images, floating cropped UI
cards. For every device screen inside every image, write down:

- screen and tab, visible values and text, theme/colour, light or dark, orientation (per device
  frame: a landscape set can still have an image of portrait devices)
- overlays: alerts, sheets, toasts, menus, keyboard, system sheets (permissions, Slide Over)
- which reference image(s) it appears in (one capture often feeds several images)

**Record the state of each screen separately.** Sets are usually shot over time with different
settings: Go Cycling's live set is blue except one dark shot in green and the Settings shot in
orange, and its History shows two real rides while its Statistics show two years of data. Never
apply one global theme or data set; every test sets its own colour, appearance and data.

Read every number on screen (timers, distances, speeds, counts, dates): they say which data the shot
used, and for recorded sessions exactly which part of a route (see "Live sessions" in
`references/screenshot-mode.md`). The user expects them to match.

Deduplicate into a scenario list, then **confirm it with the user**, flagging: screens that no longer
exist in the current app, values that look like real user data, and system-level shots. Ask whether
system-owned screens (permission sheets and the like) need regenerating at all: they rarely change
and the user may keep the old image. Each scenario becomes one full-screen capture, even if the
composite only shows part of it.

### Step 3: Understand how to reach each state

Read the app before touching it:

- Navigation: tab bar, root views, sheets, existing accessibility identifiers.
- Persistence: UserDefaults, archived files, Core Data / SwiftData, CloudKit, Keychain.
- Launch-time behaviour that would interfere: migrations, onboarding, review prompts, analytics,
  "what's new" sheets, permission prompts, iCloud sync.
- Existing UI tests and their helpers (follow the project's CLAUDE.md conventions, e.g. a required
  launch helper).

Classify each scenario: **no setup** / **on-screen taps only** / **needs seeded state**.

Common hard cases and where they're covered:
- Lists, charts and history full of data: seed an in-memory store (`references/screenshot-mode.md`).
- A live session (ride, run, workout, navigation) with a route on a map: replay a recorded route
  from one of Apple's simulated routes (`references/screenshot-mode.md`, "Live sessions").
- Permission prompts (location, photos, ...): pre-grant them with `grantPermissions` in the config.
  A permission *sheet* that is itself in the set (e.g. Health access) is captured for real: launch
  with the feature off and switch it on in the test.
- Dark mode: a `-ScreenshotAppearance dark` launch argument that screenshot mode applies with
  `.preferredColorScheme` (SwiftUI) or `overrideUserInterfaceStyle` (UIKit windows).
  `XCUIDevice.shared.appearance = .dark` logged success on iOS 26.5 but the app still drew light.
- iPad multitasking next to another app: `references/ipad-multitasking.md`.

### Step 4: Instrument the app (on a branch)

Work on a new branch, in a git worktree if the user's checkout is busy. Ask which base branch.

1. **`ScreenshotMode.swift`** (app target, whole file in `#if DEBUG`), enabled by
   `-ScreenshotMode YES`. Called first thing at launch. It writes the requested state, turns off
   analytics, sync and review prompts, skips one-off migrations, and holds transient UI (toasts,
   auto-dismissing alerts) on screen. See `references/screenshot-mode.md`.
2. **Accessibility identifiers** wherever a test needs to find something that has no stable label.
3. **`ScreenshotTests.swift`** (UI test target): one test per scenario, each ending in
   `capture("<scenario name>")`. Start from `templates/ScreenshotTests.swift`.
4. Add new files to the Xcode project. Synchronized folders (Xcode 16+) need nothing; otherwise use
   the `xcodeproj` Ruby gem and restore any comments it rewrites, so the diff is additions only.

### Step 5: Write `AppStoreScreenshots/screenshots.json`

Schema and an example are in `references/config.md`. Everything else in the folder is generated and
gitignored (see "Where things go"); `capture.py` creates or completes `AppStoreScreenshots/.gitignore`
on every run and warns if git would still track the output.

### Step 6: Capture and verify

Run `capture.py`, then `compare.py`, and read the comparison images. For each mismatch, fix the
test or the seed and re-run just that scenario with `--only`. Typical problems are in "Gotchas".

Then prove nothing ships: build Release (`xcodebuild build -configuration Release -destination
'generic/platform=iOS Simulator' CODE_SIGNING_ALLOWED=NO`) and `grep -r -a` the `.app` for the
screenshot mode's names, launch arguments and identifiers. Run the same search on the Debug build as
a control: it must find them there and nothing in Release.

### Step 7: Report

Tell the user:
- where the images are (`AppStoreScreenshots/output/<device>/NN-<scenario>.png`, one folder per
  device, numbered in config order) and that they are raw screens for their composite tool;
- each scenario that differs from the live set because the app changed (new buttons, renamed
  labels), and any bugs the captures revealed;
- anything not regenerated and why;
- what was added to the app (all DEBUG-only) and the branch it's on. Don't commit or push without asking.

## Update the recipe

Only when the user has changed their App Store set (or asks for different screens).

1. Download the new live set over the old one:
   `python3 ${CLAUDE_SKILL_DIR}/scripts/fetch_app_store_screenshots.py <appStoreId> AppStoreScreenshots/reference`.
2. Inventory it as in Step 2 and compare with the recipe's scenarios: which screens are unchanged,
   which changed (state, colour, data, numbers), which are new, which are gone. Confirm the list with
   the user.
3. Keep unchanged scenarios exactly as they are. Change, add or remove the rest, reusing the existing
   screenshot mode and helpers (Steps 3-5), and keep the `references` numbers in `screenshots.json`
   pointing at the new live images.
4. Capture and verify the changed scenarios against the new live set as in Step 6, then run a full
   replay to confirm the whole recipe still works, including the Release build check.

## New app, no listing yet

1. Get the list of screens from the user, or propose one from the app (its tabs and main flows, a
   populated state for anything that shows data, light and dark if supported) and confirm it. For
   each screen agree the state, colour theme, data and any numbers that matter, as Step 2 would have
   read them from a live image.
2. Follow Steps 3-5. Leave out `appStoreId` and `references` in `screenshots.json`; `compare.py` then
   has nothing to compare against, so check each capture by reading the images in `output/`.
3. Once the user has made and uploaded their first set, add `appStoreId` and switch to "Update the
   recipe" so the recipe follows what actually shipped.

## Gotchas (the eight that matter most; the full list is in `references/gotchas.md`)

- Launch argument values arrive as **strings**: `object(forKey:) as? Int` is always nil. Use
  `integer(forKey:)` / `bool(forKey:)` / `string(forKey:)`.
- UserDefaults and `@AppStorage` preferences can be set straight from the test with `-key value`
  launch arguments. Pin every remembered choice a screen shows.
- **Taps get dropped**, especially just after launch or while a list re-renders. Assert the content
  that matters before `capture()` and retry inputs and sheet-opening taps.
- Settle about 3 s before capturing: animations finish and iOS fades out the home indicator.
- Hold auto-dismissing UI on screen from screenshot mode rather than racing it with sleeps.
- Dark mode via screenshot mode (`.preferredColorScheme`), not `XCUIDevice.shared.appearance`.
- When a test fails, read the result bundle's "App UI hierarchy" attachment before guessing.
- Screenshot runs **find real app bugs**. Report them; work around blockers in the test, don't fix
  app behaviour on the screenshot branch unasked.

## Where things go

One standard place in every app repo. Only the config and its `.gitignore` are committed; the rest
is regenerated, and the capture script keeps it ignored:

```
<app repo>/AppStoreScreenshots/
├── screenshots.json                     committed: the replay config
├── .gitignore                           committed: ignores everything below
├── output/<device>/NN-<scenario>.png    the regenerated screens (overwritten each run)
├── output/compare/<device>-NN.png       each live image beside the captures that feed it
├── reference/<device>/NN.png            the live App Store set (fetch script)
├── .build/                              xcodebuild derived data
└── .runs/<timestamp>/                   logs, result bundles, failure attachments, fixtures
```

Output numbers follow the config's scenario order per device, so a set is ready to drop into a
composite tool in order. Copy anything worth keeping out of `output/` before the next run.

## Files

- `scripts/fetch_app_store_screenshots.py`: download the live iPhone and iPad sets for an App Store ID.
- `scripts/contact_sheet.py`: tile images into one labelled sheet.
- `scripts/capture.py`: simulators, build, run, export, rotate, strip alpha, validate sizes.
- `scripts/compare.py`: live image next to the captures that feed it.
- `references/config.md`: screenshots.json schema.
- `references/gotchas.md`: everything that went wrong once, grouped by topic.
- `references/screenshot-mode.md`: the app-side hook, with examples.
- `references/ipad-multitasking.md`: Slide Over and side-by-side windows with Safari.
- `templates/ScreenshotTests.swift`: test skeleton.
