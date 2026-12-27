import UIKit
import Vision
import XCTest

/// Lets the system itself show the card, in three ways, and photographs every step. A way passes only when the card's words can be read off the screen.
/// Simulator programs can write to the Mac's own folders, so the pictures land in /tmp/shots.
@MainActor
final class SystemCardTests: XCTestCase {
    private let shortcuts = XCUIApplication(bundleIdentifier: "com.apple.shortcuts"), board = XCUIApplication(bundleIdentifier: "com.apple.springboard")
    private var step = 0

    override func setUp() async throws { _ = words() } // The first reading is slow; it should not count as waiting for the card.

    // MARK: Pictures

    private func shoot(_ name: String, _ app: XCUIApplication? = nil) {
        step += 1
        let way = self.name.contains("Notice") ? "notice" : self.name.contains("Own") ? "own" : "spot"
        let file = URL(fileURLWithPath: String(format: "/tmp/shots/ui-%@-%02d-%@", way, step, name))
        try? XCUIScreen.main.screenshot().pngRepresentation.write(to: file.appendingPathExtension("png"))
        if let app { try? app.debugDescription.write(to: file.appendingPathExtension("txt"), atomically: true, encoding: .utf8) }
    }

    /// Pictures one after the other, to see when the card came.
    private func film(seconds: Double) -> [(at: Double, picture: Data)] {
        let start = Date.now
        var all: [(Double, Data)] = []
        while Date.now.timeIntervalSince(start) < seconds { all.append((Date.now.timeIntervalSince(start), XCUIScreen.main.screenshot().pngRepresentation)) }
        return all
    }

    /// What can be read on the screen, whichever program drew it.
    private func words(on file: Data? = nil) -> String {
        guard let picture = (file.flatMap(UIImage.init(data:)) ?? XCUIScreen.main.screenshot().image).cgImage else { return "" }
        let request = VNRecognizeTextRequest()
        request.recognitionLanguages = ["zh-Hans", "en-US"]
        do { try VNImageRequestHandler(cgImage: picture).perform([request]) } catch {
            print("READING FAILED \(error)")
            return board.debugDescription + shortcuts.debugDescription
        }
        return (request.results ?? []).compactMap { $0.topCandidates(1).first?.string }.joined(separator: " | ")
    }

    /// Waits until all these words are on the screen and says how long that took.
    @discardableResult
    private func expect(_ wanted: [String], _ name: String, within limit: Double = 12) -> Bool {
        let start = Date.now
        var seen = ""
        repeat {
            let at = Date.now.timeIntervalSince(start)
            seen = words()
            if wanted.allSatisfy({ seen.contains($0) }) {
                print("SHOWN \(name) after \(String(format: "%.1f", at)) s")
                shoot(name, board)
                return true
            }
        } while Date.now.timeIntervalSince(start) < limit
        shoot(name + "-missing", board)
        print("NOT SHOWN \(name): \(seen)")
        XCTFail("the system did not show the card: \(name)")
        return false
    }

    // MARK: Fingers

    private func passWelcome(_ app: XCUIApplication) {
        for word in ["Continue", "Get Started", "Done", "Allow"] where app.buttons[word].firstMatch.exists { app.buttons[word].firstMatch.tap(); sleep(1) }
    }

    /// The topmost element with this text that a finger could reach.
    private func reach(_ text: String, in app: XCUIApplication, wait: Double = 6, first: Bool = false) -> XCUIElement? {
        let rule = NSPredicate(format: "label CONTAINS %@ OR value CONTAINS %@ OR placeholderValue CONTAINS %@", text, text, text)
        let all = app.descendants(matching: .any).matching(rule), end = Date.now.addingTimeInterval(wait)
        repeat {
            // What was typed into a search field is not a result.
            let fields = text == "Search" ? [] : (app.searchFields.allElementsBoundByIndex + app.textFields.allElementsBoundByIndex).map(\.frame)
            let hits = all.allElementsBoundByIndex.filter { e in
                let f = e.frame
                return f.height < 200 && !fields.contains { $0.contains(CGPoint(x: f.midX, y: f.midY)) } && e.isHittable
            }
            if let hit = first ? hits.first : hits.last { return hit }
            usleep(300_000)
        } while Date.now < end
        shoot("no-\(text)", app)
        print("NOT FOUND \(text)")
        return nil
    }

    private func tap(_ text: String, in app: XCUIApplication, first: Bool = false) -> Bool {
        guard let hit = reach(text, in: app, first: first) else { return false }
        hit.tap()
        sleep(2)
        return true
    }

    private func newShortcut() -> Bool {
        shortcuts.launch()
        sleep(2)
        passWelcome(shortcuts)
        let add = shortcuts.buttons["main.button.newshortcut"].firstMatch
        guard add.waitForExistence(timeout: 5) else { shoot("no-new-button", shortcuts); return false }
        add.tap()
        // Where the phone can write shortcuts from a description, the editor is behind a button.
        let editor = shortcuts.buttons["Editor"].firstMatch
        if editor.waitForExistence(timeout: 4) { editor.tap(); sleep(2) }
        passWelcome(shortcuts)
        shoot("editor", shortcuts)
        return true
    }

    /// Adds the app's action through the search field at the bottom of the editor.
    private func addAction() -> Bool {
        guard tap("Search", in: shortcuts) else { return false }
        passWelcome(shortcuts)
        shortcuts.typeText("显示来电")
        sleep(3)
        shoot("search", shortcuts)
        guard tap("显示来电是谁", in: shortcuts) else { return false }
        shoot("action", shortcuts)
        return true
    }

    // MARK: Three ways

    func testSpotlight() {
        let spotlight = XCUIApplication(bundleIdentifier: "com.apple.Spotlight"), field = spotlight.textFields.firstMatch
        for _ in 0..<3 where !field.exists {
            XCUIDevice.shared.press(.home)
            sleep(2)
            board.swipeDown()
            _ = field.waitForExistence(timeout: 4)
        }
        guard field.exists else { shoot("no-search", board); return XCTFail("no search field") }
        field.tap()
        passWelcome(spotlight)
        field.typeText("样卡")
        sleep(3)
        shoot("results", spotlight)
        let hit = spotlight.cells.matching(NSPredicate(format: "identifier BEGINSWITH %@ AND label CONTAINS %@", "Identifier:AppViewResultCell", "样卡")).firstMatch
        guard hit.waitForExistence(timeout: 5) else { return XCTFail("the app's shortcut is not among the results") }
        hit.tap()
        expect(["骚扰推销", "来电成分表"], "card")
        sleep(1)
        shoot("card-later", board)
    }

    /// A shortcut of one's own that hands a number to the app.
    func testOwnShortcut() {
        guard newShortcut(), addAction() else { return XCTFail("the shortcut could not be built") }
        guard tap("来电号码", in: shortcuts) else { return XCTFail("no slot for the number") }
        shortcuts.typeText("6046469999")
        shoot("number", shortcuts)
        for word in ["Done", "done", "return"] where shortcuts.keyboards.buttons[word].exists { shortcuts.keyboards.buttons[word].tap(); sleep(1); break }
        let play = shortcuts.buttons.matching(NSPredicate(format: "label IN %@", ["play", "Play", "Run", "Run Shortcut"])).firstMatch
        if play.exists && play.isHittable { play.tap() } else { shoot("no-play", shortcuts); shortcuts.coordinate(withNormalizedOffset: CGVector(dx: 0.85, dy: 0.939)).tap() }
        expect(["来电成分表", "646-9999"], "card")
    }

    /// The way it works on a phone: a notice arrives, the shortcut reads it and the card appears without a touch.
    /// This machine has no Phone app, so the notices come from the test app; the build script sends them.
    func testNotice() {
        let app = XCUIApplication(bundleIdentifier: "ca.callertest.app")
        app.launchArguments = ["-notices", "1"]
        app.launch()
        let allow = board.buttons["Allow"].firstMatch
        if allow.waitForExistence(timeout: 6) { allow.tap() } else { shoot("no-question", board) }
        XCUIDevice.shared.press(.home)
        guard newShortcut(), tap("Search", in: shortcuts) else { return XCTFail("no editor") }
        passWelcome(shortcuts)
        shoot("panel", shortcuts)
        guard tap("Automation", in: shortcuts) else { return XCTFail("no list of automations") }
        let row = shortcuts.staticTexts["Notification"].firstMatch
        for _ in 0..<8 where !(row.exists && row.isHittable) { shortcuts.swipeUp(velocity: .slow) }
        guard tap("Notification", in: shortcuts, first: true) else { return XCTFail("no automation for notices") }
        shoot("trigger", shortcuts)
        // An empty slot named "App", or the first program of the list where one is already filled in.
        let program = shortcuts.buttons.matching(NSPredicate(format: "identifier == %@ OR label IN %@", "enum", ["App", "News"])).firstMatch
        guard program.waitForExistence(timeout: 5) else { return XCTFail("no program to choose") }
        program.tap()
        sleep(3)
        shoot("programs", shortcuts)
        if let search = reach("Search", in: shortcuts, wait: 3) { search.tap(); shortcuts.typeText("来电测试"); sleep(2) }
        guard tap("来电测试", in: shortcuts) else { return XCTFail("the test app is not in the list") }
        shoot("chosen", shortcuts)
        passWelcome(shortcuts)
        guard addAction(), tap("来电号码", in: shortcuts), tap("Select Variable", in: shortcuts) else { return XCTFail("the action could not be added") }
        shoot("variables", shortcuts)
        guard tap("Notification", in: shortcuts) else { return XCTFail("the notice cannot be chosen") }
        shoot("built", shortcuts)
        XCUIDevice.shared.press(.home)
        sleep(3)
        send(1, "(236) 709-0043", "")
        let pictures = film(seconds: 9)
        expect(["骚扰推销", "709-0043"], "ringing")
        if let first = pictures.first(where: { words(on: $0.picture).contains("骚扰推销") }) {
            print("SHOWN first picture with the card: \(String(format: "%.1f", first.at)) s after the notice was written; \(pictures.count) pictures in all")
            try? first.picture.write(to: URL(fileURLWithPath: "/tmp/shots/ui-notice-first.png"))
        }
        sleep(2)
        send(2, "Texas", "Martindale, TX, United States\nMissed call")
        expect(["刚才没接的电话", "709-0043"], "missed")
        send(3, "+44 20 7946 0958", "")
        expect(["7946 0958", "英国"], "abroad")
        send(4, "No Caller ID", "")
        expect(["藏了号码"], "hidden")
        XCUIDevice.shared.perform(NSSelectorFromString("pressLockButton"))
        sleep(3)
        send(5, "(217) 863-7204", "")
        expect(["863-7204", "投诉"], "locked")
    }

    /// The build script waits for these files and turns each into a notice of the test app.
    private func send(_ n: Int, _ title: String, _ body: String) {
        let notice = ["aps": ["alert": ["title": title, "body": body], "sound": "default"]]
        try? JSONSerialization.data(withJSONObject: notice).write(to: URL(fileURLWithPath: "/tmp/shots/push-\(n).json"), options: .atomic)
    }
}
