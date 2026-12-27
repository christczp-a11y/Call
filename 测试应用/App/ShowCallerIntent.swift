import AppIntents
import SwiftUI

/// Runs when the phone rings. The shortcut on the phone refers to this type, its title and its parameter: they must not change.
struct ShowCallerIntent: AppIntent {
    static let title: LocalizedStringResource = "显示来电是谁"
    static let description = IntentDescription("分析来电号码的成分，并显示出来。")
    static let openAppWhenRun = false
    static let authenticationPolicy: IntentAuthenticationPolicy = .alwaysAllowed

    @Parameter(title: "来电号码")
    var number: String

    static var parameterSummary: some ParameterSummary { Summary("显示 \(\.$number) 是谁") }

    @MainActor
    func perform() async throws -> some IntentResult & ReturnsValue<String> & ProvidesDialog & ShowsSnippetView {
        let shown = try Ringing.show(number)
        Updater.runInBackground()
        return .result(value: shown.card.headline, dialog: "\(shown.title)", view: SystemCard(card: shown.card, english: shown.english))
    }
}

struct CallerShortcuts: AppShortcutsProvider {
    static var appShortcuts: [AppShortcut] {
        AppShortcut(intent: ShowCallerIntent(), phrases: ["用\(.applicationName)查来电"], shortTitle: "显示来电是谁", systemImageName: "phone.badge.waveform")
        #if targetEnvironment(simulator)
        AppShortcut(intent: SampleCallIntent(), phrases: ["用\(.applicationName)看样卡"], shortTitle: "样卡", systemImageName: "phone")
        #endif
    }
}

#if targetEnvironment(simulator)
/// On the build machine only: the same card without having to type a number, to see how the system draws it.
struct SampleCallIntent: AppIntent {
    static let title: LocalizedStringResource = "样卡"
    static let openAppWhenRun = false

    @MainActor
    func perform() async throws -> some IntentResult & ReturnsValue<String> & ProvidesDialog & ShowsSnippetView {
        let shown = try Ringing.show("(236) 709-0043")
        return .result(value: shown.card.headline, dialog: "\(shown.title)", view: SystemCard(card: shown.card, english: shown.english))
    }
}
#endif

/// From the text of a notification to a card.
enum Ringing {
    struct Shown { let title: String, card: NumberFacts.Card, english: Bool }

    static func show(_ text: String, at now: Date = .now) throws -> Shown {
        let start = ContinuousClock.now, english = Language.english, reading = Caller.read(text)
        var log = CallLog.load()
        let ring = log.note(reading, text, at: now), count = log.count(ring)
        // The notice of a missed call without a number shows the caller who rang just before it.
        let about = reading.caller.key == nil && reading.missed && ring.key != nil ? Caller.read(ring.text) : reading
        let card = try Analyst(english: english).card(about, now: now, calls: count.calls, today: count.today)
        if ring.took == nil { log.took((ContinuousClock.now - start) / .seconds(1), ring) }
        log.save()
        let name = reading.missed ? (english ? "Missed call" : "刚才没接的电话") : (english ? "Caller Facts" : "来电成分表")
        return Shown(title: card.number.isEmpty ? name : name + "　" + card.number, card: card, english: english)
    }
}

enum Language {
    private static let key = "english"
    /// The language of the card. Chinese unless switched.
    static var english: Bool {
        get { UserDefaults.standard.bool(forKey: key) }
        set { UserDefaults.standard.set(newValue, forKey: key) }
    }
}
