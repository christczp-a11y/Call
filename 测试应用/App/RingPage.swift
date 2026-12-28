import AppIntents
import CallKit
import SwiftUI

/// The card for a phone that is in use. There a call is only a banner at the top, and the system holds back every card and notice until the call is over.
/// A program that comes to the front is neither of the two. So on an unlocked phone the app opens itself, and its card stands right below the banner.
/// On a locked phone nothing changes: there the call fills the screen and the system lays its own card over it.
@MainActor
final class RingPage: ObservableObject {
    static let shared = RingPage()
    private static let key = "staysBehind"
    /// On until switched off in the app.
    static var on: Bool {
        get { !UserDefaults.standard.bool(forKey: key) }
        set { UserDefaults.standard.set(!newValue, forKey: key) }
    }
    /// How long the system gets to bring the app to the front, no longer than the web gets for its answer. After that the call has its ordinary card.
    private static let patience = 2.5
    /// A page that has not come up in time stays ready for so long: the app may come late, or be opened by hand while the phone rings. After that the app opens on its home page.
    private static let spare = 30.0

    @Published private var shown: Ringing.Shown?
    private var stale: Date?
    /// The call to show now, if there is one.
    var call: Ringing.Shown? { if let stale, Date.now > stale { nil } else { shown } }

    func close() { shown = nil; stale = nil }
    /// The app comes to the front. A call from a while ago does not belong there any more.
    func tidy() { if shown != nil, call == nil { close() } }

    /// Whether a call is ringing at this moment. It goes into the list of calls, and tells a card that was held back from an action that ran too late.
    static var ringing: Bool { CXCallObserver().calls.contains { !$0.isOutgoing && !$0.hasConnected && !$0.hasEnded } }

    /// Shows what the phone knows at once, and the rest when the web has answered.
    private func show(_ first: Ringing.Shown, _ text: String, _ look: Task<Lookup.Answer?, Never>) {
        shown = first
        stale = nil
        Task {
            guard let answer = await look.value, let better = try? Ringing.show(text, looked: answer), shown?.title == first.title else { return }
            shown = better
        }
    }

    /// Opens the app over whatever is on the screen and shows the card there. False leaves the call to the system's card: the phone is locked, the system does not allow it, or something covers the app.
    /// In the last case the page stays where it is, so the call has both: better twice than not at all.
    func open(_ text: String, _ intent: ShowCallerIntent, _ look: Task<Lookup.Answer?, Never>, _ live: Bool) async -> Bool {
        let start = Date.now
        guard Self.on, Caller.read(text).rings, UIApplication.shared.isProtectedDataAvailable, #available(iOS 26.0, *), let first = try? Ringing.show(text, at: start, asking: Lookup.on) else { return false }
        show(first, text, look)
        let refused = await Self.toFront(intent, until: start.addingTimeInterval(Self.patience))
        let way: CallLog.Way = if let refused { .card(refused) } else { .page(Date.now.timeIntervalSince(start)) }
        CallLog.noteLast { $0.way = way; $0.live = live }
        if refused != nil { stale = start.addingTimeInterval(Self.spare) }
        return refused == nil
    }

    /// The same for a run that the system has already brought to the front.
    func present(_ text: String, _ look: Task<Lookup.Answer?, Never>) {
        guard Caller.read(text).rings, let first = try? Ringing.show(text, asking: Lookup.on) else { return }
        show(first, text, look)
        let live = Self.ringing
        CallLog.noteLast { $0.way = .page(0); $0.live = live }
    }

    @MainActor
    private final class Refusal { var reason: String? }

    /// Nil when the app is in front, else the reason why it is not.
    @available(iOS 26.0, *)
    private static func toFront(_ intent: ShowCallerIntent, until end: Date) async -> String? {
        func front() -> Bool { UIApplication.shared.applicationState == .active }
        if front() { return nil }
        guard intent.systemContext.currentMode.canContinueInForeground else { return "not offered" }
        let no = Refusal(), asking = Task { do { try await intent.continueInForeground(alwaysConfirm: false) } catch { no.reason = "\(error)" } }
        while no.reason == nil, Date.now < end {
            if front() { return nil }
            try? await Task.sleep(for: .milliseconds(40))
        }
        asking.cancel()
        if front() { return nil }
        return no.reason ?? (UIApplication.shared.applicationState == .inactive ? "covered" : "no answer")
    }
}

/// What the app shows: the page of a call that has just rung, or its home page.
struct FrontView: View {
    @ObservedObject private var page = RingPage.shared
    var body: some View {
        if let call = page.call { RingView(shown: call) { page.close() } } else { HomeView() }
    }
}

/// The card on a page of its own, below the place where the banner of the call hangs.
struct RingView: View {
    let shown: Ringing.Shown, close: () -> Void
    /// On an iPhone 13 Pro Max the banner ends 97 points below the safe area.
    static let banner: CGFloat = 108

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            CardView(card: shown.card, english: shown.english, header: shown.english ? "Caller Facts" : "来电成分表", map: shown.map)
            Button(action: close) {
                Text(shown.english ? "Close" : "关闭").font(.system(size: 19, weight: .black))
                    .frame(maxWidth: .infinity).frame(height: 54)
                    .overlay { RoundedRectangle(cornerRadius: 16).strokeBorder(.black, lineWidth: 2.5) }
                    .contentShape(Rectangle())
            }
            .buttonStyle(.plain).accessibilityIdentifier("close")
            // After the call the phone comes back to this page: the moment at which the answer is known.
            if let key = shown.key { JudgeView(key: key, english: shown.english).padding(.top, 10) }
            Spacer(minLength: 0)
        }
        .foregroundStyle(.black)
        .padding(.horizontal, 10).padding(.top, Self.banner)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .top)
        .background(Color(red: 0.865, green: 0.848, blue: 0.815))
        .preferredColorScheme(.light)
    }
}
