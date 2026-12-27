import XCTest

/// Lets the system itself show the card, in three ways, and photographs every step. A way passes only when the card is really on the screen.
/// Simulator programs can write to the Mac's own folders, so the pictures land in /tmp/shots.
@MainActor
final class SystemCardTests: XCTestCase {
    private let shortcuts = XCUIApplication(bundleIdentifier: "com.apple.shortcuts"), board = XCUIApplication(bundleIdentifier: "com.apple.springboard")
    private var step = 0

    private func shoot(_ name: String, _ app: XCUIApplication? = nil) {
        step += 1
        let way = self.name.contains("Tile") ? "tile" : self.name.contains("Own") ? "own" : "spot"
        let file = URL(fileURLWithPath: "/tmp/shots/ui-\(way)-\(step)-\(name)")
        try? XCUIScreen.main.screenshot().pngRepresentation.write(to: file.appendingPathExtension("png"))
        if let app { try? app.debugDescription.write(to: file.appendingPathExtension("txt"), atomically: true, encoding: .utf8) }
    }

    private func passWelcome() {
        for word in ["Continue", "Get Started", "Done"] where shortcuts.buttons[word].firstMatch.exists { shortcuts.buttons[word].firstMatch.tap(); sleep(1) }
    }

    /// The topmost element with this text that a finger could reach.
    private func reach(_ text: String, in app: XCUIApplication, wait: Double = 5) -> XCUIElement? {
        let all = app.descendants(matching: .any).matching(NSPredicate(format: "label CONTAINS %@ OR value CONTAINS %@", text, text)), end = Date.now.addingTimeInterval(wait)
        repeat {
            if let hit = all.allElementsBoundByIndex.last(where: { $0.isHittable }) { return hit }
            usleep(400_000)
        } while Date.now < end
        return nil
    }

    /// The card's own words, wherever the system draws them.
    private func cardIsUp() -> Bool {
        let words = NSPredicate(format: "label CONTAINS %@ OR label CONTAINS %@", "来电成分表", "骚扰推销")
        return [board, shortcuts].contains { $0.descendants(matching: .any).matching(words).firstMatch.exists }
    }

    /// Runs something that should bring up the card. When the system refuses, it says so in a notice: close it and try again.
    private func run(_ start: () -> Void) {
        for _ in 0..<3 {
            start()
            sleep(3)
            shoot("card", board)
            let notice = shortcuts.alerts.firstMatch
            guard notice.exists else { break }
            print("REFUSED \(notice.label)")
            notice.buttons.firstMatch.tap()
            sleep(3)
        }
        try? shortcuts.debugDescription.write(toFile: "/tmp/shots/ui-last-shortcuts.txt", atomically: true, encoding: .utf8)
        XCTAssertTrue(cardIsUp(), "the system did not show the card")
    }

    func testTile() {
        shortcuts.launch()
        sleep(2)
        passWelcome()
        shoot("start", shortcuts)
        guard let tile = reach("样卡", in: shortcuts) else { return XCTFail("the app's shortcut is not on the screen") }
        run { tile.tap() }
    }

    /// The way it works on a phone: a shortcut of one's own that hands a number to the app.
    func testOwnShortcut() {
        shortcuts.launch()
        sleep(2)
        passWelcome()
        guard let add = reach("Create Shortcut", in: shortcuts) else { return XCTFail("no button for a new shortcut") }
        add.tap()
        sleep(2)
        passWelcome()
        let search = shortcuts.searchFields.firstMatch
        if search.waitForExistence(timeout: 5) { search.tap(); search.typeText("显示来电"); sleep(2) }
        shoot("search", shortcuts)
        guard let action = reach("显示来电是谁", in: shortcuts) else { return XCTFail("the app's action is not in the list") }
        action.tap()
        sleep(2)
        shoot("action", shortcuts)
        if let slot = reach("来电号码", in: shortcuts) { slot.tap(); sleep(1); shortcuts.typeText("6046469999"); sleep(1) }
        shoot("number", shortcuts)
        let play = shortcuts.buttons.matching(NSPredicate(format: "label IN %@ OR identifier IN %@", ["Run", "Play", "Run Shortcut"], ["Run", "Play", "play", "play.fill"])).firstMatch
        guard play.exists else { return XCTFail("no button to run the shortcut") }
        run { play.tap() }
    }

    func testSpotlight() {
        XCUIDevice.shared.press(.home)
        sleep(1)
        XCUIDevice.shared.press(.home)
        sleep(1)
        board.swipeDown()
        let spotlight = XCUIApplication(bundleIdentifier: "com.apple.Spotlight"), field = spotlight.textFields.firstMatch
        guard field.waitForExistence(timeout: 5) else { shoot("no-search", board); return XCTFail("no search field") }
        field.tap()
        field.typeText("样卡")
        sleep(3)
        shoot("results", spotlight)
        guard let hit = reach("样卡", in: spotlight) else { return XCTFail("the app's shortcut is not among the results") }
        run { hit.tap() }
    }
}
