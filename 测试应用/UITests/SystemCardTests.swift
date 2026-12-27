import XCTest

/// Lets the system itself show the card: runs the app's shortcut from the Shortcuts app and photographs every step.
/// Simulator programs can write to the Mac's own folders, so the pictures land in /tmp/shots.
final class SystemCardTests: XCTestCase {
    private var step = 0

    @MainActor
    private func shoot(_ name: String, _ app: XCUIApplication? = nil) {
        step += 1
        let file = URL(fileURLWithPath: String(format: "/tmp/shots/ui%02d-%@", step, name))
        try? XCUIScreen.main.screenshot().pngRepresentation.write(to: file.appendingPathExtension("png"))
        if let app { try? app.debugDescription.write(to: file.appendingPathExtension("txt"), atomically: true, encoding: .utf8) }
    }

    @MainActor
    func testCardFromShortcuts() throws {
        continueAfterFailure = true
        let shortcuts = XCUIApplication(bundleIdentifier: "com.apple.shortcuts"), board = XCUIApplication(bundleIdentifier: "com.apple.springboard")
        shortcuts.launch()
        sleep(3)
        for word in ["Continue", "Get Started", "OK", "Done"] where shortcuts.buttons[word].firstMatch.exists { shortcuts.buttons[word].firstMatch.tap(); sleep(2) }
        shoot("start", shortcuts)
        let tile = shortcuts.descendants(matching: .any).matching(NSPredicate(format: "label CONTAINS %@", "样卡")).firstMatch
        if !tile.exists {
            for word in ["Shortcuts", "All Shortcuts", "Library", "App Shortcuts", "来电测试"] where !tile.exists {
                let hit = shortcuts.descendants(matching: .any).matching(NSPredicate(format: "label == %@", word)).allElementsBoundByIndex.first { $0.isHittable }
                hit?.tap()
                sleep(2)
            }
            var pulls = 0
            while !tile.exists, pulls < 4 { shortcuts.swipeUp(); sleep(1); pulls += 1 }
            shoot("search", shortcuts)
        }
        guard tile.waitForExistence(timeout: 5) else { return XCTFail("the app's shortcut is not on screen") }
        tile.tap()
        sleep(4)
        shoot("card", board)
        try? shortcuts.debugDescription.write(toFile: "/tmp/shots/ui-card-shortcuts.txt", atomically: true, encoding: .utf8)
        sleep(4)
        shoot("later", board)
    }
}
