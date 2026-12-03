# screenshots.json

Lives at `AppStoreScreenshots/screenshots.json` in the app repo. Every path is relative to the
config file's folder.

```json
{
  "appStoreId": "1529225315",
  "app": {
    "project": "../HexaCalc.xcodeproj",
    "scheme": "HexaCalc",
    "bundleId": "com.example.HexaCalc",
    "testTarget": "HexaCalcUITests",
    "testClass": "ScreenshotTests"
  },
  "placeholderFiles": {
    "../TelemetryDeck.xcconfig": "HexaCalcAppID =\n"
  },
  "devices": {
    "iphone": {
      "simulator": "Screenshots iPhone 6.9",
      "deviceType": "com.apple.CoreSimulator.SimDeviceType.iPhone-17-Pro-Max",
      "runtime": "com.apple.CoreSimulator.SimRuntime.iOS-26-5",
      "display": "iphone-6.9"
    },
    "ipad": {
      "simulator": "Screenshots iPad 13",
      "deviceType": "com.apple.CoreSimulator.SimDeviceType.iPad-Pro-13-inch-M5-12GB",
      "runtime": "com.apple.CoreSimulator.SimRuntime.iOS-26-5",
      "display": "ipad-13",
      "orientation": "landscapeLeft"
    }
  },
  "locale": {"language": "en-US", "locale": "en_US"},
  "scenarios": [
    {"name": "hexadecimal", "test": "testHexadecimal", "references": {"iphone": ["01"], "ipad": ["01", "02"]}},
    {"name": "multitasking-slide-over", "test": "testMultitaskingSlideOver", "devices": ["ipad"], "references": {"ipad": ["03"]}}
  ]
}
```

| Key | Meaning |
|---|---|
| `appStoreId` | Numeric App Store ID, for `fetch_app_store_screenshots.py`. |
| `app.project` / `app.workspace` | One of the two. Use the workspace if the app uses CocoaPods or a workspace for SPM. |
| `app.scheme` | Scheme whose test action includes the UI test target. |
| `app.bundleId` | The app's bundle ID. |
| `app.testTarget`, `app.testClass` | Where the scenario tests live. |
| `placeholderFiles` | Files the build needs but git doesn't have (gitignored `.xcconfig`s with keys). Created only if missing; never overwritten. |
| `devices.<key>` | One entry per device class. The key (`iphone`, `ipad`) names the output and reference folders. |
| `simulator` | Name of the dedicated simulator. Created if missing. Never use the user's own simulators: runs erase them. |
| `deviceType`, `runtime` | `xcrun simctl list devicetypes` / `runtimes` identifiers. Omit `runtime` for the newest iOS runtime. |
| `display` | App Store Connect display class used to validate sizes: `iphone-6.9`, `iphone-6.5`, `ipad-13`. |
| `orientation` | `portrait` (default), `landscapeLeft` or `landscapeRight`. Must match what the tests set. |
| `locale` | Simulator language and region. Omit to follow the Mac (not recommended). |
| `statusBar` | Overrides for `simctl status_bar` (`time`, `batteryLevel`, ...). Default 9:41, full bars, full battery. |
| `eraseSimulators` | Default `true`: erase each simulator before a run. |
| `grantPermissions` | `simctl privacy` services to grant the app before each run, e.g. `["location-always", "photos"]`, so permission prompts never cover a screen. |
| `fixtures` | Files generated into `.runs/<timestamp>/fixtures/` before the tests run; tests find the folder in the `SCREENSHOT_FIXTURES` environment variable and can pass paths on to the app as launch arguments. Kinds: `{"locationScenario": "City Bicycle Ride", "seconds": 940}` writes the first `seconds` (here, all) of one of Apple's simulated routes (`City Run`, `City Bicycle Ride`, `Freeway Drive`) as JSON points `{t, latitude, longitude, speed, course}`. Generated at capture time so Apple's data is never committed. |
| `paths` | Override `reference`, `output`, `.build` and `.runs` folder names. |
| `scenarios[].name` | Output file name, and the name the test passes to `capture()`. |
| `scenarios[].test` | Test method that captures it. One test may capture several scenarios. |
| `scenarios[].devices` | Limit to some device keys (default: all). |
| `scenarios[].orientation` | Overrides the device's `orientation` for this scenario, on every device it runs on, for a set that mixes orientations on one device (portrait iPads in one image of a landscape set). The test must set the same. |
| `scenarios[].references` | Per device, the live image numbers (`reference/<device>/NN.png`) this capture appears in. Used by `compare.py`. |

Output: `output/<device>/<NN>-<name>.png`, numbered in scenario order per device, plus
`output/compare/` from `compare.py`. Logs and result bundles: `.runs/<timestamp>/`.

Display sizes accepted by App Store Connect (portrait; landscape is the same swapped):

| display | sizes | simulator that produces one |
|---|---|---|
| `iphone-6.9` | 1260×2736, 1290×2796, 1320×2868 | iPhone 17 Pro Max (1320×2868) |
| `iphone-6.5` | 1242×2688, 1284×2778 | iPhone 11 Pro Max (1242×2688) |
| `ipad-13` | 2064×2752, 2048×2732 | iPad Pro 13-inch (M4/M5) (2064×2752) |

Apple only requires one iPhone size (6.9", or 6.5" if no 6.9" set is provided) and the 13" iPad
size if the app runs on iPad; smaller displays are scaled from those. Up to 10 screenshots per size.
