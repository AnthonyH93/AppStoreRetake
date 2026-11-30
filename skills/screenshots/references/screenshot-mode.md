# The app-side screenshot hook

A single DEBUG-only file in the app target. The UI test launches the app with `-ScreenshotMode YES`
plus scenario arguments; the hook turns those into the app's real persisted state before anything
reads it. The app then renders that state normally, so the screenshot is real.

## Rules

1. Whole file inside `#if DEBUG`, and every call site too. Release builds must not change.
2. Called **first thing** at launch (`application(_:didFinishLaunchingWithOptions:)` before anything
   else, or the SwiftUI `App.init`), so it runs before any code reads preferences or opens a store.
3. Read launch arguments through `UserDefaults` (a `-Key value` argument lands in the argument
   domain). Values are strings: use `integer(forKey:)`, `bool(forKey:)`, `string(forKey:)`, never
   `object(forKey:) as? Int`. Check `object(forKey:) != nil` to tell "not passed" from 0/false.
4. Write state through the app's own persistence code (its archiver, its Core Data stack), not by
   reimplementing file formats.
5. Turn off everything that could change a capture or leak out of a screenshot run: analytics,
   iCloud/CloudKit sync, review prompts, onboarding, "what's new" sheets, one-off upgrade migrations.
6. Make seeded data deterministic: fixed values, fixed seeds, dates relative to "now" only when the
   screen needs recent data (then the shot changes daily: say so).
7. Seeded content should be plausible and correct (if the app computes something, the seed should
   be something the app could have computed: check arithmetic, totals, units).
8. Hold transient UI on screen (auto-dismissing alerts, toasts) while screenshot mode is on.
9. Document every argument at the top of the file.

## Example (UIKit app, archived preferences, in-memory history)

```swift
#if DEBUG
import UIKit

// -ScreenshotMode YES               enable
// -ScreenshotColour <0-9>           theme colour index, default 3
// -ScreenshotTextColour YES|NO      colour the output text, default NO
// -ScreenshotHistory phone|pad      seed the calculation history
enum ScreenshotMode {
    static var isActive: Bool { UserDefaults.standard.bool(forKey: "ScreenshotMode") }

    static func prepareLaunch() {
        guard isActive else { return }
        let preferences = UserPreferences(
            colour: ColourNumberConverter.getColourFromIndex(index: integer("ScreenshotColour", default: 3)),
            setCalculatorTextColour: UserDefaults.standard.bool(forKey: "ScreenshotTextColour"),
            telemetryEnabled: false
            /* ...every other preference at its default... */)
        DataPersistence.savePreferences(userPreferences: preferences)
        // Skip one-off migrations that would otherwise rewrite these preferences
        UserDefaults.standard.set(true, forKey: "UpdatedIconSetupComplete")
    }

    private static func integer(_ key: String, default value: Int) -> Int {
        UserDefaults.standard.object(forKey: key) == nil ? value : UserDefaults.standard.integer(forKey: key)
    }
}
#endif
```

Call sites:

```swift
// AppDelegate.application(_:didFinishLaunchingWithOptions:), first line
#if DEBUG
ScreenshotMode.prepareLaunch()
#endif

// Where an auto-dismissing alert is scheduled
var dismissesItself = true
#if DEBUG
dismissesItself = !ScreenshotMode.isActive
#endif
```

## Seeded databases (Core Data / SwiftData)

- Swap in an **in-memory store** in screenshot mode, so seeding never touches the developer's data
  and every launch starts from the same contents.
- **Turn off CloudKit** for that store (`cloudKitContainerOptions = nil`), or seeded data syncs to the
  signed-in iCloud account.
- Seed synchronously before the first view reads the store, or show nothing until seeding finishes.
- Anything derived from the data (records, totals, achievements) must be derived the app's way, from
  the seeded data, not seeded separately.
- Data placed relative to "now" changes with the date (list dates, "past 7 days" charts, percentage
  changes). The simulator clock can't be frozen, so those screens differ from day to day. Make the
  shape robust instead (e.g. recent periods always busier than earlier ones, so comparisons always
  point the same way), and tell the user which screens will vary.

## Live sessions (a ride, run, or workout in progress)

Playing a route in real time takes minutes per shot and the timer differs by a second or two
between runs. Instead, replay a recorded route through the app's own location pipeline at once:

1. In screenshot-mode config, add a `locationScenario` fixture (see `config.md`): the capture script
   extracts the first N seconds of one of Apple's simulated routes, which follow real streets.
2. The test passes the fixture path to the app (`-ScreenshotRideFile <path>`), puts the simulator at
   the route's last point (`XCUIDevice.shared.location`, iOS 16.4+), and taps the real Start button.
3. In the app, after the session starts: stop live location updates, then call the app's own
   `locationManager(_:didUpdateLocations:)` once per recorded point, with timestamps ending now.
   Distance, speed and the map's route line are then computed by the real code.
4. Stop anything that would change while the screenshot settles: staleness/auto-pause timers, and
   the elapsed-time timer (show a fixed value and don't tick). Don't write to HealthKit.

### Matching the live set's numbers exactly

If the live shots were recorded on one of Apple's simulated routes, the numbers on screen say where.
Extract the whole route (`"seconds": 940` for City Bicycle Ride) and search it:

- **Current speed** is the speed of the last point received, and the routes' speeds have two decimals,
  so a shown speed (26.03 km/h = 7.2306 m/s) usually matches only a handful of points. Pick the one
  whose position matches the location dot on the live map.
- **Distance** is the sum of point-to-point distances from where the ride started, so the start point
  is wherever the cumulative distance up to the end point equals the shown distance.
- **The timer is less than the wall time** when the app auto-pauses at stops (the route has long
  stops: City Bicycle Ride stands still for 33 s at points 253-285 and 91 s at 532-622). Don't
  re-create auto-pause; state the timer explicitly (`<from>-<to>@<timer seconds>`).
- A unique value, like the top speed in a ride detail, pins which part of the route a completed ride
  covered.
- **Compute distances the way the app does.** A haversine estimate was ~0.1% off
  `CLLocation.distance(from:)`, enough to show 24.13 km/h where the live set had 24.05. Search for
  segments with a small Swift script that uses CoreLocation (`swift script.swift route.json` runs on
  the Mac), and match every derived value on screen (distance, average speed = distance / timer),
  varying both the start and the end point. When no segment matches every rounded value, say which
  one differs.
- Rides recorded back to back can be checked against the times in the list (a ride starting a few
  seconds after the previous one ended).

Go Cycling's live set matched exactly this way: the ride in progress is points 30-375 (2.09 km,
00:05:18), History's rides 31-432 (2.49 km, 6m 12s, 24.05 km/h) and 457-787 with a 247.7 s timer (1.6 km, 4m 7s, 23.23 km/h: timers display whole seconds, so allow fractions when matching), and the dark shot is
the instant a ride started at point 854 (0.0 km, 22.72 km/h).

Seed completed rides through the app's own save path (`storeBikeRide`) with fixed dates taken from
the live set, so the list and detail screens are identical on every run and every day.
