import CallKit
import SwiftUI
import UserNotifications

@main
struct CallerTestApp: App {
    var body: some Scene { WindowGroup { SetupView() } }
}

@MainActor
final class SetupModel: ObservableObject {
    @Published var labelStatus = "正在检查…"
    @Published var labelReady = false
    @Published var notificationsReady = false
    @Published var busy = false
    @Published var result = ""
    @Published var history = ""

    /// Sideloading tools change bundle identifiers, so the extension's one is read at run time.
    private var directoryID: String? {
        guard let folder = Bundle.main.builtInPlugInsURL,
              let items = try? FileManager.default.contentsOfDirectory(at: folder, includingPropertiesForKeys: nil) else { return nil }
        for case let bundle? in items.map({ Bundle(url: $0) }) {
            let info = bundle.object(forInfoDictionaryKey: "NSExtension") as? [String: Any]
            if info?["NSExtensionPointIdentifier"] as? String == "com.apple.callkit.call-directory" { return bundle.bundleIdentifier }
        }
        return nil
    }

    func refresh() async {
        let settings = await UNUserNotificationCenter.current().notificationSettings()
        notificationsReady = settings.authorizationStatus == .authorized
        let d = UserDefaults.standard
        history = "上次运行：B \(d.string(forKey: "lastB") ?? "还没有") · C \(d.string(forKey: "lastC") ?? "还没有")"
        guard let id = directoryID else { labelStatus = "没找到号码库组件"; return }
        do {
            let status = try await CXCallDirectoryManager.sharedInstance.enabledStatusForExtension(withIdentifier: id)
            if status != .enabled { labelReady = false }
            labelStatus = status == .enabled ? (labelReady ? "已装好" : "开关已开，点下面装入") : "开关还没开"
        } catch {
            labelStatus = "检查失败：\(error.localizedDescription)"
        }
    }

    func load() async {
        guard let id = directoryID else { return }
        busy = true
        defer { busy = false }
        do {
            try await CXCallDirectoryManager.sharedInstance.reloadExtension(withIdentifier: id)
            labelReady = true
            labelStatus = "已装好 \((try? LabelStore().count) ?? 0) 个号码"
        } catch {
            labelStatus = "装入失败，错误 \((error as NSError).code)"
        }
    }

    func openSettings() async { try? await CXCallDirectoryManager.sharedInstance.openSettings() }

    func allowNotifications() async {
        _ = try? await UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound])
        await refresh()
    }

    func tryNow() async {
        result = await CallerDisplay.show("(604) 224-9376") + "（测试号码）"
        await refresh()
    }
}

struct SetupView: View {
    @StateObject private var model = SetupModel()
    @Environment(\.scenePhase) private var phase

    var body: some View {
        NavigationStack {
            List {
                Section("第 1 步：来电画面上的公司名（A）") {
                    Text(model.labelStatus)
                    Button("打开系统开关") { Task { await model.openSettings() } }
                    Button(model.busy ? "正在装入…" : "装入号码库") { Task { await model.load() } }.disabled(model.busy)
                }
                Section("第 2 步：通知") {
                    if model.notificationsReady { Text("已允许") } else {
                        Button("允许通知") { Task { await model.allowNotifications() } }
                    }
                }
                Section("第 3 步：试一下") {
                    Button("现在显示一次") { Task { await model.tryNow() } }
                    if !model.result.isEmpty { Text(model.result) }
                    Button("清掉显示") { Task { await CallerDisplay.clearActivities() } }
                }
                Section { Text(model.history).font(.footnote).foregroundStyle(.secondary) }
            }
            .navigationTitle("来电测试")
        }
        .task {
            await model.refresh()
            #if targetEnvironment(simulator)
            await model.tryNow()
            #endif
        }
        .onChange(of: phase) { _, new in if new == .active { Task { await model.refresh() } } }
    }
}
