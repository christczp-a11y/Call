import AppIntents
import SwiftUI

/// Runs when the phone rings. A saved shortcut finds this action by the name of the type and of its parameter: those must never change. The words shown to people may.
struct ShowCallerIntent: AppIntent {
    static let title: LocalizedStringResource = "Show who is calling"
    static let description = IntentDescription("Shows what a number says about the caller, while the phone rings.")
    static let openAppWhenRun = false
    static let authenticationPolicy: IntentAuthenticationPolicy = .alwaysAllowed

    @Parameter(title: "Caller's number")
    var number: String

    static var parameterSummary: some ParameterSummary { Summary("Show who \(\.$number) is") }

    @MainActor
    func perform() async throws -> some IntentResult & ReturnsValue<String> & ProvidesDialog & ShowsSnippetView {
        let ring = try await Ringing.answer(number)
        Updater.runInBackground()
        guard let shown = ring else { throw Quiet.end }
        if let seconds = SelfClosing.seconds(number), await !SelfClosing.keep(shown, self, seconds) { throw Quiet.end }
        return .result(value: shown.card.headline, dialog: "\(shown.title)", view: SystemCard(card: shown.card, english: shown.english, map: shown.map))
    }
}

/// Ends a run without a card and without an error message: to the system it looks as if the person had cancelled it.
enum Quiet {
    static let end = CocoaError(.userCancelled)
}

struct CallerShortcuts: AppShortcutsProvider {
    static var appShortcuts: [AppShortcut] {
        AppShortcut(intent: ShowCallerIntent(), phrases: ["Check a caller with \(.applicationName)"], shortTitle: "Show who is calling", systemImageName: "phone.badge.waveform")
        #if targetEnvironment(simulator)
        AppShortcut(intent: SampleCallIntent(), phrases: ["Show a sample from \(.applicationName)"], shortTitle: "Sample card", systemImageName: "phone")
        #endif
    }
}

#if targetEnvironment(simulator)
/// On the build machine only: the same card without having to type a number, to see how the system draws it.
struct SampleCallIntent: AppIntent {
    static let title: LocalizedStringResource = "Sample card"
    static let openAppWhenRun = false

    @MainActor
    func perform() async throws -> some IntentResult & ReturnsValue<String> & ProvidesDialog & ShowsSnippetView {
        guard let shown = try Ringing.show("(236) 709-0043") else { throw Quiet.end }
        return .result(value: shown.card.headline, dialog: "\(shown.title)", view: SystemCard(card: shown.card, english: shown.english))
    }
}
#endif

/// From the text of a notification to a card.
enum Ringing {
    struct Shown { let title: String, card: NumberFacts.Card, english: Bool; var map: UIImage? = nil }

    /// The card for a notice that has just come. Where our own tables do not know the owner, the web is asked first; that takes about a second, and never more than two and a half.
    @MainActor
    static func answer(_ text: String) async throws -> Shown? {
        let now = Date.now
        guard Lookup.on, let digits = try Analyst(english: Language.english).question(Caller.read(text)) else { return try show(text, at: now) }
        let looked = await Lookup.ask(digits)
        return try show(text, at: now, looked: looked)
    }

    /// Nil where a card would only be in the way. The system keeps a card on the screen until it is closed by hand, and holds back the next call's card until then.
    /// So a call gets one card: none for the notice that it was missed. And none for a name: the phone shows it, and the card would cover it.
    static func show(_ text: String, at now: Date = .now, looked: Lookup.Answer? = nil) throws -> Shown? {
        let start = ContinuousClock.now, english = Language.english, reading = Caller.read(text)
        var log = CallLog.load()
        let ring = log.note(reading, text, at: now), count = log.count(ring)
        defer { log.save() }
        if case .name = reading.caller, reading.label == nil { return nil }
        if reading.missed, ring.at != now { return nil }        // it rang before, and had its card then
        var card = try Analyst(english: english).card(reading, now: now, calls: count.calls, today: count.today, online: looked?.online)
        let others = log.neighbours(ring)
        if others > 0 {
            let row = NumberFacts.Row(label: english ? "Similar numbers called" : "同号段打过你", value: english ? "\(others) other number\(others == 1 ? "" : "s")" : "另外 \(others) 个号码", times: "")
            card.rows.insert(row, at: reading.label == nil ? 0 : 1)
        }
        if ring.took == nil { log.took((ContinuousClock.now - start) / .seconds(1) + (looked?.seconds ?? 0), ring, looked?.online.look) }
        let name = reading.missed ? (english ? "Missed call" : "刚才没接的电话") : (english ? "Caller Facts" : "来电成分表")
        return Shown(title: card.number.isEmpty ? name : name + (english ? " · " : "　") + card.number, card: card, english: english, map: looked?.map)
    }
}

enum Language {
    private static let key = "chinese"
    /// The language of the app and of the card. English unless switched.
    static var english: Bool {
        get { !UserDefaults.standard.bool(forKey: key) }
        set { UserDefaults.standard.set(!newValue, forKey: key) }
    }
}
