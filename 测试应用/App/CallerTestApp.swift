import CallKit
import SwiftUI
import UserNotifications

@main
struct CallerTestApp: App {
    var body: some Scene { WindowGroup { SetupView() } }
}

@MainActor
final class SetupModel: ObservableObject {
    @Published var switchOn = false
    @Published var labelStatus = "正在检查…"
    @Published var notificationsReady = false
    @Published var testing = false
    @Published var busy = false
    @Published var history = ""

    func refresh() async {
        let settings = await UNUserNotificationCenter.current().notificationSettings()
        notificationsReady = settings.authorizationStatus == .authorized
        testing = CallerDisplay.testing
        let d = UserDefaults.standard
        history = "上次来电：\nB \(d.string(forKey: "lastB") ?? "还没有")\nC \(d.string(forKey: "lastC") ?? "还没有")"
        guard !busy else { return }
        guard let id = CallerDisplay.directoryID else { labelStatus = "没找到号码库组件"; return }
        do {
            switchOn = try await CXCallDirectoryManager.sharedInstance.enabledStatusForExtension(withIdentifier: id) == .enabled
            let loaded = SharedNames.loadedVersion == SharedNames.libraryVersion
            labelStatus = !switchOn ? "系统开关还没开" : loaded ? "已装好，\(libraryCount) 个号码" : "开关已开，还没装入"
        } catch {
            switchOn = false
            labelStatus = "检查不了，错误 \((error as NSError).code)"
        }
    }

    private var libraryCount: Int { (try? LabelStore().count) ?? 0 }

    func load() async { await run("装入") { try await CallerDisplay.reloadDirectory() } }
    func endTest() async { await run("清除") { try await CallerDisplay.endTest() } }

    private func run(_ action: String, _ work: () async throws -> Void) async {
        busy = true
        labelStatus = "正在\(action)，可能要一两分钟…"
        var failure: String?
        do { try await work() } catch { failure = "\(action)失败，错误 \((error as NSError).code)" }
        busy = false
        await refresh()
        if let failure { labelStatus = failure }
    }

    func openSettings() async { try? await CXCallDirectoryManager.sharedInstance.openSettings() }

    func allowNotifications() async {
        _ = try? await UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound])
        await refresh()
    }

    func startTest() async {
        CallerDisplay.startTest()
        await refresh()
    }
}

struct SetupView: View {
    @StateObject private var model = SetupModel()
    @Environment(\.scenePhase) private var phase

    var body: some View {
        NavigationStack {
            List {
                Section("第 1 步：号码库") {
                    Text(model.labelStatus)
                    Button("打开系统开关") { Task { await model.openSettings() } }
                    Button("装入号码库") { Task { await model.load() } }.disabled(model.busy)
                }
                Section("第 2 步：通知") {
                    if model.notificationsReady { Text("已允许") } else {
                        Button("允许通知") { Task { await model.allowNotifications() } }
                    }
                }
                Section {
                    if model.testing { Text("测试进行中，现在打电话") } else {
                        Button("开始测试") { Task { await model.startTest() } }
                    }
                    Button("结束测试并清除") { Task { await model.endTest() } }.disabled(model.busy)
                } header: {
                    Text("第 3 步：测试")
                } footer: {
                    Text("15 分钟内，库里没有的号码会显示「测试成功」。")
                }
                Section { Text(model.history).font(.footnote).foregroundStyle(.secondary) }
            }
            .navigationTitle("来电测试")
        }
        .task {
            await model.refresh()
            #if targetEnvironment(simulator)
            await SelfCheck.run()
            #endif
        }
        .onChange(of: phase) { _, new in if new == .active { Task { await model.refresh() } } }
    }
}

#if targetEnvironment(simulator)
/// Runs on the build machine only and writes one line per check to Documents/check.txt.
enum SelfCheck {
    static func run() async {
        var log = ""
        func check(_ name: String, _ ok: Bool) { log += "CHECK \(ok ? "ok" : "FAILED") \(name)\n" }
        check("normalize local", LabelStore.normalize("(604) 224-9376") == 16042249376)
        check("normalize +1 with second line", LabelStore.normalize("+1 (604) 224-9376\nMissed call") == 16042249376)
        check("contact name is skipped", LabelStore.normalize("Mom") == nil)
        var previous: Int64 = 0, sorted = true, n = 0
        try? LabelStore().forEach { number, name in
            if number <= previous || name.isEmpty { sorted = false }
            previous = number; n += 1
            return true
        }
        check("library sorted, \(n) entries", sorted && n > 200_000)
        SharedNames.found = [17372508034: "测试成功"]
        check("shared names are kept", SharedNames.found[17372508034] == "测试成功")
        SharedNames.found = [:]
        UserDefaults.standard.removeObject(forKey: "testUntil")
        let known = await CallerDisplay.show("(604) 224-9376")
        check("known number: \(known)", known.contains("Hydro"))
        let unknown = await CallerDisplay.show("(604) 555-0100")
        check("unknown number gets no invented name", unknown == CallerDisplay.unknown && SharedNames.found.isEmpty)
        let contact = await CallerDisplay.show("Mom")
        check("contact: \(contact)", contact == "通讯录里的人")
        log += "CHECK done\n"
        try? log.write(to: URL.documentsDirectory.appending(path: "check.txt"), atomically: true, encoding: .utf8)
    }
}
#endif
