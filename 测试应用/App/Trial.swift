#if targetEnvironment(simulator)
import AppIntents
import OSLog
import SwiftUI

/// On the build machine only. Tries ways to end a run without a card, and to change or take away a card that is on the screen already.
/// A line such as "#f" in the notice chooses the way; what happens is written to the system's log.
@MainActor
enum Trial {
    static var live: Ringing.Shown?
    static var closing = false
    private static let trace = Logger(subsystem: "ca.callertest.app", category: "trial")
    static func note(_ text: String) { trace.notice("TRIAL \(text, privacy: .public)") }

    /// The card to show, or nil when the notice asks for nothing special.
    static func begin(_ text: String) throws -> Ringing.Shown? {
        note("notice: " + text.replacingOccurrences(of: "\n", with: " / "))
        guard let way = text.split(separator: "\n").first(where: { $0.hasPrefix("#") }).map(String.init) else { return nil }
        guard var shown = try Ringing.show(text) else { return nil }
        live = shown
        closing = false
        switch way {
        case "#b": throw CancellationError()                                    // another way to end quietly
        case "#c": shown.empty = true                                           // a result without words and without a view
        case "#d": LiveCard.reload(); note("live card asked for"); throw Quiet.end
        case "#i": LiveCard.reload(); note("live card asked for"); later(20, "taking the live card away") { closing = true; LiveCard.reload() }; throw Quiet.end
        case "#e": later(10, "another card instead") { live = try? Ringing.show("(217) 863-7204"); LiveCard.reload() }
        case "#f", "#h": later(10, "a snippet that fails") { closing = true; NoCard.reload() }
        case "#g", "#k": later(10, "a snippet without content") { closing = false; NoCard.reload() }
        default: break
        }
        return shown
    }

    private static func later(_ seconds: Double, _ what: String, _ work: @escaping @MainActor () -> Void) {
        Task { @MainActor in
            try? await Task.sleep(for: .seconds(seconds))
            note(what)
            work()
        }
    }
}

struct LiveCard: SnippetIntent {
    static let title: LocalizedStringResource = "来电卡片"
    static let isDiscoverable = false

    @MainActor
    func perform() async throws -> some IntentResult & ShowsSnippetView {
        Trial.note("LiveCard drawn, closing \(Trial.closing), \(Trial.live?.title ?? "nothing")")
        guard !Trial.closing, let shown = Trial.live else { throw Quiet.end }
        return .result(view: CardView(card: shown.card.short(false), english: false, header: "来电成分表").padding(10))
    }
}

struct NoCard: SnippetIntent {
    static let title: LocalizedStringResource = "没有卡片"
    static let isDiscoverable = false

    @MainActor
    func perform() async throws -> some IntentResult & ShowsSnippetView {
        Trial.note("NoCard drawn, fails \(Trial.closing)")
        guard !Trial.closing else { throw Quiet.end }
        return .result(view: Color.clear.frame(height: 0))
    }
}
#endif
