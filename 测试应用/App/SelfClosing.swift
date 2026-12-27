import AppIntents
import CallKit
import OSLog
import SwiftUI

/// A card that takes itself away. The system keeps a result on the screen until "Done" is pressed, and holds back the next call's card until then.
/// A question is over as soon as the app stops waiting for the answer. So this card is a question with two answers: close it, or keep it.
/// It is switched on in the app, and off at first: the build machine has no calls, so nobody has seen it on a phone that rings.
@MainActor
enum SelfClosing {
    private static let key = "selfClosing"
    static var on: Bool {
        get { UserDefaults.standard.bool(forKey: key) }
        set { UserDefaults.standard.set(newValue, forKey: key) }
    }
    /// Longer than a phone rings here before the voicemail answers.
    static let stay = 40.0

    /// How long the card for this notice stays, or nil for one that waits for "Done".
    static func seconds(_ text: String) -> Double? {
        #if targetEnvironment(simulator)
        if let line = text.split(separator: "\n").first(where: { $0.hasPrefix("#q") }) { return Double(line.dropFirst(2)) }
        #endif
        return on ? stay : nil
    }

    /// True when the card should stay: the person wants to keep it, or this phone cannot ask at the moment.
    static func keep(_ shown: Ringing.Shown, _ intent: ShowCallerIntent, _ seconds: Double) async -> Bool {
        await Question(shown).ask(intent, seconds)
    }

    /// One card on the screen. The first thing that happens ends it: an answer, the time, or another caller.
    @MainActor
    private final class Question: NSObject, CXCallObserverDelegate {
        private let shown: Ringing.Shown, start = Date.now, calls = CXCallObserver()
        private var waiting: CheckedContinuation<Bool, Never>?
        private var first: UUID?

        init(_ shown: Ringing.Shown) { self.shown = shown }

        func ask(_ intent: ShowCallerIntent, _ seconds: Double) async -> Bool {
            await withCheckedContinuation { waiting = $0; begin(intent, seconds) }
        }

        private func begin(_ intent: ShowCallerIntent, _ seconds: Double) {
            calls.setDelegate(self, queue: .main)
            first = calls.calls.first { !$0.isOutgoing && !$0.hasConnected && !$0.hasEnded }?.uuid      // the one that is ringing
            let words: (LocalizedStringResource, LocalizedStringResource) = shown.english ? ("Keep", "Close") : ("留着", "关闭")
            let answers = ConfirmationActionName.custom(acceptLabel: words.0, acceptAlternatives: [], denyLabel: words.1, denyAlternatives: [])
            Task {
                do {
                    try await intent.requestConfirmation(actionName: answers, dialog: "\(shown.title)") { SystemCard(card: shown.card, english: shown.english, map: shown.map) }
                    end(keep: true, "kept")
                } catch { end(keep: Date.now.timeIntervalSince(start) < 0.5, "\(error)") }
            }
            later(seconds, "time is up")
        }

        private func later(_ seconds: Double, _ why: String) {
            Task { try? await Task.sleep(for: .seconds(seconds)); end(keep: false, why) }
        }

        private func end(keep: Bool, _ why: String) {
            #if targetEnvironment(simulator)
            Logger(subsystem: "ca.callertest.app", category: "card").notice("CARD \(self.shown.title, privacy: .public) \(self.waiting == nil ? "already over" : keep ? "stays" : "goes", privacy: .public) after \(Date.now.timeIntervalSince(self.start)) s: \(why, privacy: .public)")
            #endif
            waiting?.resume(returning: keep)
            waiting = nil
        }

        nonisolated func callObserver(_ observer: CXCallObserver, callChanged call: CXCall) {
            let id = call.uuid, over = call.hasEnded, answered = call.hasConnected
            MainActor.assumeIsolated { changed(id, over, answered) }
        }

        /// What the phone says about its calls only ever shortens the time. Where it says nothing, the card stays for the whole time.
        private func changed(_ id: UUID, _ over: Bool, _ answered: Bool) {
            let age = Date.now.timeIntervalSince(start)
            if first == nil { first = id }
            if id != first {
                if !over, age > 3 { end(keep: false, "another caller") }
            } else if over || answered { later(max(8, 10 - age), "the call is over or was answered") }
        }
    }
}
