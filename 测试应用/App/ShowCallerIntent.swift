import AppIntents
import CallKit
import SwiftUI
import UserNotifications

/// Shows who is calling. Each place carries its own letter, so a test call tells which ones appear:
/// A = name on the call screen from the first ring, B = name written to the call screen during the call,
/// C = our own notification, D = the shortcut's result card.
struct ShowCallerIntent: AppIntent {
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
    private static let testKey = "testUntil"

    /// Only while a test is on may an unknown number get a made-up name. Real callers never do.
    static var testing: Bool { UserDefaults.standard.double(forKey: testKey) > Date.now.timeIntervalSince1970 }

    static func startTest() {
        UserDefaults.standard.set(Date.now.addingTimeInterval(15 * 60).timeIntervalSince1970, forKey: testKey)
    }

    /// Removes the names the test wrote, so the test can be repeated and leaves nothing behind.
    static func endTest() async throws {
        UserDefaults.standard.removeObject(forKey: testKey)
        SharedNames.found = [:]
        SharedNames.loadedVersion = nil
        try await reloadDirectory()
    }

    static func show(_ text: String) async -> String {
        // People in Contacts arrive as a name, not a number: leave those calls alone.
        guard let number = LabelStore.normalize(text) else { return "通讯录里的人" }
        let known = SharedNames.found[number] ?? (try? LabelStore().name(for: number)) ?? nil
        let name = known ?? (testing ? "测试成功" : unknown)
        await notify(name, text)
        if known == nil, testing {
            SharedNames.found[number] = name
            do {
                let start = Date.now
                try await reloadDirectory()
                record("B", String(format: "已写入，用了 %.1f 秒", Date.now.timeIntervalSince(start)))
            } catch {
                record("B", "没写入，错误 \((error as NSError).code)")
            }
        }
        return name
    }

    static func reloadDirectory() async throws {
        guard let id = directoryID else { throw LabelStore.Failure.missing }
        try await CXCallDirectoryManager.sharedInstance.reloadExtension(withIdentifier: id)
    }

    static var directoryID: String? {
        guard let folder = Bundle.main.builtInPlugInsURL,
              let items = try? FileManager.default.contentsOfDirectory(at: folder, includingPropertiesForKeys: nil) else { return nil }
        return items.compactMap { Bundle(url: $0) }.first {
            ($0.object(forInfoDictionaryKey: "NSExtension") as? [String: Any])?["NSExtensionPointIdentifier"] as? String == "com.apple.callkit.call-directory"
        }?.bundleIdentifier
    }

    private static func notify(_ name: String, _ text: String) async {
        let center = UNUserNotificationCenter.current()
        guard await center.notificationSettings().authorizationStatus == .authorized else { return record("C", "没发出，通知没允许") }
        let content = UNMutableNotificationContent()
        content.title = "C · \(name)"
        content.body = text
        content.sound = .default
        do {
            try await center.add(UNNotificationRequest(identifier: UUID().uuidString, content: content, trigger: nil))
            record("C", "已发出")
        } catch {
            record("C", "没发出")
        }
    }

    private static func record(_ key: String, _ text: String) {
        UserDefaults.standard.set("\(Date.now.formatted(date: .omitted, time: .standard)) \(text)", forKey: "last\(key)")
    }
}
