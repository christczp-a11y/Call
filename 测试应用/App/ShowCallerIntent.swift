import AppIntents
import SwiftUI

/// Runs when the phone rings. A saved shortcut finds this action by the name of the type and of its parameter: those must never change. The words shown to people may.
struct ShowCallerIntent: AppIntent {
    static let title: LocalizedStringResource = "Show who is calling"
    static let description = IntentDescription("Shows what a number says about the caller, while the phone rings.")
    static let authenticationPolicy: IntentAuthenticationPolicy = .alwaysAllowed
    /// Works in the background, and may come to the front when it asks to.
    @available(iOS 26.0, *)
    static let supportedModes: IntentModes = [.background, .foreground(.dynamic)]

    @Parameter(title: "Caller's number")
    var number: String

    static var parameterSummary: some ParameterSummary { Summary("Show who \(\.$number) is") }

    @MainActor
    func perform() async throws -> some IntentResult & ReturnsValue<String> & ProvidesDialog & ShowsSnippetView {
        // The web is asked at once, whichever way the card goes.
        let look = Task { await Ringing.look(number) }, live = RingPage.ringing
        Updater.runInBackground()
        if await RingPage.shared.open(number, self, look, live) { throw Quiet.end }
        guard let shown = try await Ringing.answer(number, look) else { throw Quiet.end }
        CallLog.noteLast { $0.live = live }
        if let seconds = SelfClosing.seconds(number), await !SelfClosing.keep(shown, self, seconds) { throw Quiet.end }
        return .result(value: shown.card.headline, dialog: "\(shown.title)", view: SystemCard(card: shown.card, english: shown.english, map: shown.map))
    }
}

/// The same with the app always in front. For a phone where the action above is not let through while a call is a banner.
struct OpenCallerIntent: AppIntent {
    static let title: LocalizedStringResource = "Show who is calling, full screen"
    static let description = IntentDescription("Opens the app and shows what a number says about the caller.")
    static let openAppWhenRun = true

    @Parameter(title: "Caller's number")
    var number: String

    static var parameterSummary: some ParameterSummary { Summary("Open the app and show who \(\.$number) is") }

    @MainActor
    func perform() async throws -> some IntentResult {
        RingPage.shared.present(number, Task { await Ringing.look(number) })
        return .result()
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
    struct Shown { let title: String, card: NumberFacts.Card, english: Bool; var map: UIImage? = nil, key: String? = nil }

    /// What the web says about the caller. Nil where our own tables know the owner, or there is nothing to ask.
    @MainActor
    static func look(_ text: String) async -> Lookup.Answer? {
        guard Lookup.on, let digits = try? Analyst(english: Language.english).question(Caller.read(text)) else { return nil }
        return await Lookup.ask(digits)
    }

    /// The card for a notice that has just come. It waits for the web, about a second and never more than two and a half.
    @MainActor
    static func answer(_ text: String, _ look: Task<Lookup.Answer?, Never>) async throws -> Shown? {
        let now = Date.now, looked = await look.value
        return try show(text, at: now, looked: looked)
    }

    /// Nil where a card would only be in the way. The system keeps a card on the screen until it is closed by hand, and holds back the next call's card until then.
    /// So a call gets one card: none for the notice that it was missed. And none for a name: the phone shows it, and the card would cover it.
    /// `asking`: the web is still being asked, and this card will be replaced by one with the answer.
    static func show(_ text: String, at now: Date = .now, looked: Lookup.Answer? = nil, asking: Bool = false) throws -> Shown? {
        let start = ContinuousClock.now, english = Language.english, reading = Caller.read(text)
        var log = CallLog.load()
        let ring = log.note(reading, text, at: now), count = log.count(ring)
        defer { log.save() }
        if case .name = reading.caller, reading.label == nil { return nil }
        if reading.missed, ring.at != now { return nil }        // it rang before, and had its card then
        let analyst = try Analyst(english: english), waiting = asking && analyst.question(reading) != nil
        var card = analyst.card(reading, now: now, calls: count.calls, today: count.today, online: waiting ? .asking : looked?.online)
        let others = log.neighbours(ring)
        if others > 0 {
            let row = NumberFacts.Row(label: english ? "Similar numbers called" : "同号段打过你", value: english ? "\(others) other number\(others == 1 ? "" : "s")" : "另外 \(others) 个号码", times: "")
            card.rows.insert(row, at: reading.label == nil ? 0 : 1)
        }
        if ring.took == nil, !waiting { log.took((ContinuousClock.now - start) / .seconds(1) + (looked?.seconds ?? 0), ring, looked?.online.look, card.marked ? nil : card.said) }
        let name = reading.missed ? (english ? "Missed call" : "刚才没接的电话") : (english ? "Caller Facts" : "来电成分表")
        return Shown(title: card.number.isEmpty ? name : name + (english ? " · " : "　") + card.number, card: card, english: english, map: looked?.map, key: ring.key)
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
