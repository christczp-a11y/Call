import Foundation
import UIKit

/// The tables that come with the app, plus the complaint list that the phone extends by itself.
enum Library {
    static let folder = Bundle.main.url(forResource: "Data", withExtension: nil)!
    /// How many numbers this phone can name, or knows a web page of, without a connection.
    static let known = (try? NameList(file: folder.appending(path: "names.bin")))?.count
    private static let own = URL.applicationSupportDirectory.appending(path: "complaints.bin")

    /// The newer of the list that came with the app and the one this phone has extended.
    static func complaints() throws -> Complaints {
        let shipped = try Complaints(data: Data(contentsOf: folder.appending(path: "complaints.bin"), options: .alwaysMapped))
        guard let mine = try? Complaints(data: Data(contentsOf: own, options: .alwaysMapped)), mine.published > shipped.published else { return shipped }
        return mine
    }

    static func save(_ list: Data) throws {
        try FileManager.default.createDirectory(at: .applicationSupportDirectory, withIntermediateDirectories: true)
        try list.write(to: own, options: [.atomic, .completeFileProtectionUntilFirstUserAuthentication])
        var file = own, values = URLResourceValues()
        values.isExcludedFromBackup = true
        try file.setResourceValues(values)
    }
}

/// Turns the text of a notification, or a typed number, into a card. Works without a connection; `online` is what a look on the web has brought, if there was one.
final class Analyst {
    private let facts: NumberFacts, names: NameList?, saved: Saved?, marks: Marks
    /// Numbers from outside North America; opened only when one rings.
    private lazy var world = try? World(folder: Library.folder.appending(path: "world"))

    /// `home`: the provinces the phone is in, read off its clock. It stays on the phone like everything else. `book`: false leaves the list of owners closed, for tests of what the web brings.
    init(english: Bool, home: Set<String>? = NumberFacts.home(), book: Bool = true) throws {
        facts = try NumberFacts(folder: Library.folder, complaints: Library.complaints(), english: english, home: home)
        names = book ? try? NameList(file: Library.folder.appending(path: "names.bin")) : nil
        saved = SavedNumbers.load()
        marks = Marks.load()
    }

    /// The number to ask the web about. Nil where that would be pointless: the owner's name is known, nobody can hold the number, or there is none.
    func question(_ reading: Caller.Reading) -> String? {
        guard case .number(let digits) = reading.caller, !reading.missed, (names?.entry(for: digits)?.source ?? .seen) == .seen, facts.asks(digits) else { return nil }
        // What the owner of the phone has said stands anyway, so nobody else needs to hear of this number again.
        if let key = reading.caller.key, marks.all[key] != nil { return nil }
        return digits
    }

    func card(_ reading: Caller.Reading, now: Date = .now, calls: Int = 1, today: Int = 1, online: NumberFacts.Online? = nil) -> NumberFacts.Card {
        var near: Saved.Near?
        if case .number(let digits) = reading.caller { near = saved?.near(digits) }
        if let card = facts.card(for: reading, names: names, world: { world }, now: now, calls: calls, today: today, online: online, near: near, mark: reading.caller.key.flatMap { marks.all[$0]?.mark }) { return card }
        // Only a name came: somebody in the contacts. There is no number to analyse, and the card says no more than that.
        return NumberFacts.Card(headline: facts.english ? "In your contacts" : "通讯录里的人", note: facts.english ? "The phone showed a name, not a number" : "手机显示的是名字，不是号码",
                                number: "", parts: [], rows: [], spam: 0, centre: 0, shop: 0, person: 0, showsParts: false)
    }
}

/// Fetches the newest complaints from the regulator's open interface. The request carries a date and nothing else.
actor Updater {
    static let shared = Updater()
    private var running = false
    private static let checkedKey = "complaintsChecked"

    static var checked: Date? { UserDefaults.standard.object(forKey: checkedKey) as? Date }
    static var due: Bool { checked.map { Date.now.timeIntervalSince($0) > 12 * 3600 } ?? true }

    /// Returns how many complaints were new.
    @discardableResult
    func run() async throws -> Int {
        guard !running else { return 0 }
        running = true
        defer { running = false }
        let list = try Library.complaints()
        var pages = try await fetch(list, recent: false, atMost: 8)
        if pages == nil { pages = try await fetch(list, recent: true, atMost: 8) }
        guard let pages else { throw URLError(.dataLengthExceedsMaximum) }
        let grown = try list.adding(pages)
        if grown.new > 0 { try Library.save(grown.file) }
        UserDefaults.standard.set(Date.now, forKey: Self.checkedKey)
        return grown.new
    }

    /// Nil when the last page allowed is still full.
    private func fetch(_ list: Complaints, recent: Bool, atMost: Int) async throws -> [Data]? {
        var pages: [Data] = []
        while pages.count < atMost {
            let (data, response) = try await URLSession.shared.data(from: list.page(pages.count, recent: recent))
            guard (response as? HTTPURLResponse)?.statusCode == 200 else { throw URLError(.badServerResponse) }
            pages.append(data)
            if try Complaints.rows(data) < Complaints.page { return pages }
        }
        return nil
    }

    /// Runs on after the app has left the screen, or after a card has been shown for a ring.
    @MainActor
    static func runInBackground() {
        guard due else { return }
        var id = UIBackgroundTaskIdentifier.invalid
        func end() { UIApplication.shared.endBackgroundTask(id); id = .invalid }
        id = UIApplication.shared.beginBackgroundTask { end() }
        Task { @MainActor in
            _ = try? await shared.run()
            end()
        }
    }
}
