import ActivityKit
import AppIntents
import SwiftUI
import UserNotifications

/// Each way to show the result carries its own letter, so one test call tells which ones appear:
/// A = caller label (Call Directory), B = Live Activity, C = our notification, D = the shortcut's own card.
struct ShowCallerIntent: LiveActivityIntent {
    static let title: LocalizedStringResource = "显示来电是谁"
    static let description = IntentDescription("查来电号码属于哪家公司，并显示出来。")
    static let openAppWhenRun = false
    static let authenticationPolicy: IntentAuthenticationPolicy = .alwaysAllowed

    @Parameter(title: "来电号码")
    var number: String

    static var parameterSummary: some ParameterSummary { Summary("显示 \(\.$number) 是谁") }

    func perform() async throws -> some IntentResult & ReturnsValue<String> & ProvidesDialog & ShowsSnippetView {
        let name = await CallerDisplay.show(number)
        return .result(value: name, dialog: "D · \(name)", view: CallerCard(name: name, number: number))
    }
}

struct CallerCard: View {
    let name: String
    let number: String
    var body: some View {
        VStack(spacing: 4) {
            Text("D · \(name)").font(.title2.bold())
            Text(number).foregroundStyle(.secondary)
        }
        .padding()
    }
}

struct CallerShortcuts: AppShortcutsProvider {
    static var appShortcuts: [AppShortcut] {
        AppShortcut(intent: ShowCallerIntent(), phrases: ["用\(.applicationName)查来电"],
                    shortTitle: "显示来电是谁", systemImageName: "phone.badge.waveform")
    }
}

enum CallerDisplay {
    static let unknown = "没查到，不代表安全"

    static func lookUp(_ text: String) -> String {
        guard let number = LabelStore.normalize(text), let name = try? LabelStore().name(for: number) else { return unknown }
        return name
    }

    static func show(_ text: String) async -> String {
        let name = lookUp(text)
        await clearActivities()
        let state = CallerAttributes.ContentState(name: name, number: text)
        let activity = try? Activity.request(
            attributes: CallerAttributes(),
            content: .init(state: state, staleDate: .now.addingTimeInterval(60), relevanceScore: 100))
        record("B", activity != nil)

        let content = UNMutableNotificationContent()
        content.title = "C · \(name)"
        content.body = text
        content.sound = .default
        content.interruptionLevel = .timeSensitive
        do {
            try await UNUserNotificationCenter.current().add(
                UNNotificationRequest(identifier: UUID().uuidString, content: content, trigger: nil))
            record("C", true)
        } catch {
            record("C", false)
        }
        return name
    }

    static func clearActivities() async {
        for old in Activity<CallerAttributes>.activities { await old.end(nil, dismissalPolicy: .immediate) }
    }

    private static func record(_ key: String, _ ok: Bool) {
        let time = Date.now.formatted(date: .omitted, time: .standard)
        UserDefaults.standard.set("\(time) \(ok ? "已发出" : "没发出")", forKey: "last\(key)")
    }
}
