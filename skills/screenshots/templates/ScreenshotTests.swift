//
//  ScreenshotTests.swift
//
//  App Store screenshot scenarios, one test per screen. Each test launches the app in screenshot
//  mode (see the app's ScreenshotMode.swift), so the starting state comes from launch arguments,
//  makes a few on-screen interactions and captures the screen as an attachment named after the
//  scenario. Run by capture.py (screenshots.json); skipped in normal test runs.
//

import XCTest

final class ScreenshotTests: XCTestCase {

    private var app: XCUIApplication!

    private var isPad: Bool {
        UIDevice.current.userInterfaceIdiom == .pad
    }

    override func setUpWithError() throws {
        // capture.py sets TEST_RUNNER_SCREENSHOTS=1; the TEST_RUNNER_ prefix is stripped on arrival
        try XCTSkipUnless(ProcessInfo.processInfo.environment["SCREENSHOTS"] == "1",
                          "Screenshot scenarios only run from the capture script")
        continueAfterFailure = false
        app = XCUIApplication()
        // Must match each device's "orientation" in screenshots.json. A scenario with its own
        // "orientation" sets it again in its test, before launching.
        XCUIDevice.shared.orientation = isPad ? .landscapeLeft : .portrait
    }

    // MARK: - Scenarios

    func testExample() {
        launch(["-ScreenshotSomething", "value"])
        // Short on-screen interactions only; persisted state comes from the launch arguments
        app.tabBars.buttons["History"].tap()
        XCTAssertTrue(app.staticTexts["Expected content"].waitForExistence(timeout: 5))
        capture("example")
    }

    // MARK: - Helpers

    private func launch(_ arguments: [String] = []) {
        app.launchArguments = ["-ScreenshotMode", "YES"] + arguments
        // If the project has its own launch helper for UI tests (extra reset arguments), use it here
        app.launch()
        // Wait for something that only exists once the first screen is ready
        XCTAssertTrue(app.wait(for: .runningForeground, timeout: 10))
    }

    private func capture(_ name: String) {
        // Let transitions and animations finish, and give iOS time to fade out the home indicator
        // (it hides itself after a moment without touches; with 1 s it varied between runs)
        Thread.sleep(forTimeInterval: 3.0)
        let attachment = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        attachment.name = name  // must equal the scenario "name" in screenshots.json
        attachment.lifetime = .keepAlways
        add(attachment)
    }
}
