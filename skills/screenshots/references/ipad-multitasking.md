# iPad multitasking shots (iPadOS 26)

Verified on the iPadOS 26.5 simulator (iPad Pro 13-inch (M5)), which defaults to **Windowed Apps**.
Everything below is driven from XCUITest; no manual steps.

## What's in the accessibility tree

- A window that fills the screen has **no window controls**. Once it is smaller, SpringBoard exposes
  `springboard.buttons["window-controls:<bundle id>"]` (label "Window Controls, <App name>").
- Tapping it shows macOS-style buttons: `Close-button`, `Minimize-button`, `Zoom-button`.
- **Pressing and holding `Zoom-button`** (about 1.2 s) opens the arrange menu. Its buttons, by label:
  `Left`, `Right`, `Top`, `Bottom` (move & resize), `Fill`, `Left and Right`, `Arrange thirds`,
  `Quarters` (fill & arrange), and `Enter Slide Over`.
- The resize handle is the window's bottom right corner: `press(forDuration: 0.5, thenDragTo:)`
  from normalized offset (0.995, 0.995) shrinks the window.

## Recipe: app next to Safari

1. `safari.launch()`, then `XCUIDevice.shared.system.open(url)`; wait for `safari.webViews.firstMatch`.
   If Safari's own window controls exist, it was left tiled by an earlier run: arrange it `Fill`.
2. Launch the app (screenshot mode) and set up its screen.
3. Shrink it with the resize handle; wait for its window controls to exist.
4. `safari.activate()` and wait for its web view, then `app.activate()`. An app launched full screen
   sometimes sends the full screen window behind it away, so shrinking alone can leave the Home
   Screen behind your window instead of Safari. Re-activating both makes it deterministic.
5. Arrange:
   - Slide Over: `Enter Slide Over` (your app slides over Safari on the right).
   - Side by side: `Left and Right` puts the window it's chosen from on the **left**. To get Safari
     left and your app right, choose it from your app first (that tiles Safari, which gives Safari
     window controls), then choose it again from Safari's controls.
6. Capture.
7. Teardown: activate the app, arrange `Fill` if its window controls exist, terminate Safari.

Known limitation: Safari's status bar shows a "◀ <your app>" back link in these shots. Launching
Safari first, pressing Home before opening the URL, and typing the URL into Safari all left it in
place. Composites usually crop the status bar; mention it to the user.

Also, in the normal launch helper, if the app's window controls exist after launch (the window is
not full screen), arrange `Fill` before continuing. iPadOS remembers window arrangements across
launches; erasing the simulator before each run (capture.py's default) avoids it entirely.

## Pitfalls

- Use a stable page. apple.com changes daily and shows a region banner outside the US (it goes by
  IP address, so the simulator locale doesn't help). Wikipedia articles work well.
- Each `system.open(url)` adds a Safari tab; tabs show as a tab bar in the capture. Erase the
  simulator between runs.
- Don't type URLs into Safari: it has several elements labelled "Address" (`textFields` and
  `buttons`), queries without `.firstMatch` fail with "multiple matching elements", and the first
  match isn't always the focused field.
- The window controls draw over the top left of the app's window: anything the app puts there
  (buttons, labels) will be covered in windowed shots. Report it as an app layout issue.
