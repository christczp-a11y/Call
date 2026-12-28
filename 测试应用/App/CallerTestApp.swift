import BackgroundTasks
import SwiftUI
import UserNotifications

@main
struct CallerTestApp: App {
    @Environment(\.scenePhase) private var phase

    var body: some Scene {
        WindowGroup { FrontView() }
            .onChange(of: phase) { _, now in if now == .background { Self.planUpdate(); RingPage.shared.close() } else { RingPage.shared.tidy() } }
            .backgroundTask(.appRefresh(Self.updateTask)) {
                await Self.planUpdate()
                await SavedNumbers.refresh()
                _ = try? await Updater.shared.run()
            }
    }

    static let updateTask = "ca.callertest.app.update"
    static func planUpdate() {
        let request = BGAppRefreshTaskRequest(identifier: updateTask)
        request.earliestBeginDate = .now.addingTimeInterval(8 * 3600)
        try? BGTaskScheduler.shared.submit(request)
    }
}

@MainActor
final class HomeModel: ObservableObject {
    @Published var typed = "" { didSet { if typed != oldValue { work() } } }
    @Published var english = Language.english { didSet { Language.english = english; reload() } }
    @Published var selfClosing = SelfClosing.on { didSet { SelfClosing.on = selfClosing } }
    @Published var opens = RingPage.on { didSet { RingPage.on = opens } }
    @Published var online = Lookup.on { didSet { Lookup.on = online; work() } }
    @Published private(set) var contacts = SavedNumbers.on
    @Published private(set) var banner = Banner.State.off
    /// The owner said no when the system asked.
    @Published private(set) var refused = false
    @Published private(set) var card: NumberFacts.Card?
    /// The typed number has rung this phone: its owner can say what kind of call it was.
    @Published private(set) var heard: String?
    @Published private(set) var score = Marks().score
    @Published private(set) var map: UIImage?
    @Published private(set) var rings: [CallLog.Ring] = []
    @Published private(set) var list: (count: Int, until: Date)?
    @Published private(set) var updating = false
    @Published private(set) var problem: String?
    private var analyst: Analyst?
    /// The answer for the number that is typed in now. Gone with the next one.
    private var looked: (digits: String, answer: Lookup.Answer)?
    private var looking: Task<Void, Never>?

    func reload() {
        do {
            analyst = try Analyst(english: english)
            let complaints = try Library.complaints()
            list = (complaints.count, complaints.published)
        } catch { problem = "\(error)" }
        rings = CallLog.load().rings.reversed()
        score = Marks.load().score
        work()
    }

    func switchContacts() {
        Task {
            if contacts { SavedNumbers.switchOff(); refused = false } else { refused = await !SavedNumbers.switchOn() }
            contacts = SavedNumbers.on
            reload()
        }
    }

    /// Contacts change while the app is away.
    func refreshContacts() async {
        guard contacts else { return }
        await SavedNumbers.refresh()
        reload()
    }

    /// The switches for this are in the system settings, so they are read again each time the app comes to the front.
    func refreshBanner() async { await Banner.refresh { banner = $0 } }

    private func work() {
        looking?.cancel()
        map = nil
        let text = typed.trimmingCharacters(in: .whitespacesAndNewlines), reading = Caller.read(text)
        let key = reading.caller.key
        heard = key != nil && rings.contains { $0.key == key } ? key : nil
        guard let analyst, !text.isEmpty else { card = nil; return }
        guard online, let digits = analyst.question(reading) else { card = analyst.card(reading); return }
        if let looked, looked.digits == digits {
            card = analyst.card(reading, online: looked.answer.online)
            map = looked.answer.map
            return
        }
        // The card stands at once with what is on the phone, and is replaced when the web has answered.
        card = analyst.card(reading, online: .asking)
        looking = Task {
            let answer = await Lookup.ask(digits)
            guard !Task.isCancelled else { return }
            if answer.online == .failed { card = analyst.card(reading, online: .failed); return }
            looked = (digits, answer)
            work()
        }
    }

    func headline(_ ring: CallLog.Ring) -> String {
        guard ring.key != nil else { return english ? "In your contacts, no card" : "有名字，没弹卡" }
        // The name itself is not kept, so the list cannot repeat what the card said.
        if ring.look == .found { return english ? "Owner found online, tap to see" : "网上查到主人，点开看" }
        return analyst?.card(Caller.read(ring.text)).headline ?? ""
    }

    func update(force: Bool) async {
        guard force || Updater.due, !updating else { return }
        updating = true
        problem = nil
        do { try await Updater.shared.run() } catch { problem = english ? "The update failed. The list on this phone still works." : "这次没更新到。手机里已有的资料照常能用。" }
        updating = false
        reload()
    }

    func clearCalls() {
        var log = CallLog.load()
        log.clear()
        log.save()
        reload()
    }
}

struct HomeView: View {
    @StateObject private var model = HomeModel()
    @Environment(\.scenePhase) private var phase
    @FocusState private var typing: Bool

    private func say(_ zh: String, _ en: String) -> String { model.english ? en : zh }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 18) {
                top
                TextField(say("输入任意号码", "Type any number"), text: $model.typed)
                    .font(.system(size: 24, weight: .bold)).keyboardType(.phonePad).focused($typing)
                    .padding(.horizontal, 14).frame(height: 56)
                    .overlay { RoundedRectangle(cornerRadius: 14).strokeBorder(.black, lineWidth: 2.5) }
                    .accessibilityIdentifier("number")
                if let card = model.card {
                    CardView(card: card, english: model.english, header: say("来电成分表", "Caller Facts"), map: model.map)
                    if let key = model.heard { JudgeView(key: key, english: model.english) { model.reload() }.id(key) }
                    Button(say("清空", "Clear")) { model.typed = ""; typing = false }.font(.system(size: 16, weight: .bold))
                } else {
                    samples
                }
                calls
                setting
                data
            }
            .foregroundStyle(.black).tint(.black)
            .padding(18)
        }
        .scrollDismissesKeyboard(.immediately)
        .background(Color(red: 0.865, green: 0.848, blue: 0.815))
        .preferredColorScheme(.light)
        .task {
            model.reload()
            #if targetEnvironment(simulator)
            // On the build machine this app plays the Phone app: it has to be allowed to show notices.
            if UserDefaults.standard.bool(forKey: "notices") { _ = try? await UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound]); return }
            await SelfCheck.run()
            model.reload()
            if let number = UserDefaults.standard.string(forKey: "typed") { model.typed = number }
            #endif
            Task { await model.refreshBanner() }
            await model.update(force: false)
        }
        .onChange(of: phase) { _, now in
            if now == .active { model.reload(); Task { await model.refreshBanner() }; Task { await model.refreshContacts(); await model.update(force: false) } }
        }
    }

    private var top: some View {
        HStack(alignment: .firstTextBaseline) {
            Text(say("来电成分表", "Caller Facts")).font(.system(size: 32, weight: .black))
            Spacer()
        }
    }

    private var samples: some View {
        VStack(alignment: .leading, spacing: 0) {
            title(say("先试几个", "Try these"))
            ForEach(Self.examples) { e in
                row(say(e.zh, e.en), e.number) { model.typed = e.number }
            }
        }
    }
    /// Numbers of institutions, numbers reserved for examples, and numbers from public complaints. None belongs to a private person.
    private struct Example: Identifiable { let zh: String, en: String, number: String; var id: String { number } }
    private static let examples = [
        Example(zh: "加拿大被投诉过的号码", en: "Reported number, Canada", number: "(236) 709-0043"), Example(zh: "被投诉多次的号码", en: "Reported many times", number: "(217) 863-7204"),
        Example(zh: "警察局，号码被冒用", en: "Police number, often spoofed", number: "(604) 646-9999"), Example(zh: "警察局，从不用它打出", en: "Police line, never calls out", number: "(604) 717-3321"),
        Example(zh: "政府机构", en: "Government", number: "(833) 977-8287"), Example(zh: "没人在用的号码", en: "Number not in use", number: "(604) 555-0142"),
        Example(zh: "英国", en: "United Kingdom", number: "+44 20 7946 0958"), Example(zh: "藏起来的号码", en: "Hidden number", number: "No Caller ID")
    ]

    @ViewBuilder private var calls: some View {
        VStack(alignment: .leading, spacing: 0) {
            title(say("打来过的电话", "Recent calls"))
            if model.rings.isEmpty {
                Text(say("还没有。下一个电话响的时候，这里会多一行。", "None yet. The next call adds a line here.")).font(.system(size: 15)).padding(.vertical, 10)
            }
            ForEach(model.rings.prefix(30)) { r in
                let number = r.key == nil ? "" : Caller.clean(r.text).components(separatedBy: "\n")[0]
                row(model.headline(r), r.at.formatted(.dateTime.month(.defaultDigits).day().hour().minute()), number + looked(r)) { if !number.isEmpty { model.typed = number } }
            }
            let s = model.score
            if s.normal + s.spam > 0 {
                Text(say("你判过 \(s.normal + s.spam) 个。\(s.normal) 个正常的，被写成骚扰的有 \(s.accused) 个。\(s.spam) 个骚扰的，提醒过的有 \(s.warned) 个。", "You marked \(s.normal + s.spam). Of \(s.normal) normal, the card called \(s.accused) spam. Of \(s.spam) spam, it warned about \(s.warned).")).font(.system(size: 15)).padding(.vertical, 10)
            } else if !model.rings.isEmpty {
                Text(say("点开一个，告诉它是正常还是骚扰。标过正常的，以后不会再写成骚扰。", "Tap a call and mark it normal or spam. A number marked normal is never called spam again.")).font(.system(size: 15)).padding(.vertical, 10)
            }
            if !model.rings.isEmpty {
                Button(say("清除这些记录", "Clear this list")) { model.clearCalls() }.font(.system(size: 15, weight: .semibold)).underline().padding(.top, 10)
            }
        }
    }

    /// "　上网查到，0.7 秒": how long the card took, and what came of the look on the web.
    private func looked(_ r: CallLog.Ring) -> String {
        let how = [r.way.map(way), r.live == false ? say("挂断后才轮到", "ran after the call") : nil].compactMap(\.self)
        return web(r) + (how.isEmpty ? "" : "\n" + how.joined(separator: say("，", ", ")))
    }

    /// Where the card of a call went on an unlocked phone. Tells a test call apart from a guess.
    private func way(_ way: CallLog.Way) -> String {
        switch way {
        case .page(let seconds): say("整屏，\(String(format: "%.1f", seconds)) 秒", "Full screen in \(String(format: "%.1f", seconds)) s")
        case .card(let why): say("没能整屏：\(why)", "No full screen: \(why)")
        }
    }

    private func web(_ r: CallLog.Ring) -> String {
        guard let look = r.look, let took = r.took else { return "" }
        let time = String(format: "%.1f", took)
        return switch look {
        case .found: say("　上网查到，\(time) 秒", "  found online in \(time) s")
        case .nothing: say("　网上没主人，\(time) 秒", "  no owner online, \(time) s")
        case .failed: say("　等了 \(time) 秒，没连上网", "  no connection, \(time) s")
        }
    }

    private var setting: some View {
        VStack(alignment: .leading, spacing: 0) {
            title(say("设置", "Settings"))
            row(say("语言", "Language"), model.english ? "English" : "中文") { model.english.toggle() }.accessibilityIdentifier("language")
            row(say("没锁屏时整屏显示", "Full screen while in use"), model.opens ? say("开", "On") : say("关", "Off")) { model.opens.toggle() }
                .accessibilityIdentifier("opens")
            Text(say("手机没锁屏时，来电只是顶上一条横幅，苹果会把卡片压到挂断以后。打开这一项，应用会自己跳出来，卡片在横幅下面。看完从底边往右滑，回到刚才的画面。", "While you use the phone, a call is only a banner, and iOS holds our card back until it ends. With this on, the app opens itself and shows the card below the banner. Swipe right along the bottom edge to go back.")).font(.system(size: 15)).padding(.vertical, 10)
            row(say("苹果来电横条里写名字", "Names in Apple's call banner"), banner) { Task { await Banner.openSettings() } }
                .accessibilityIdentifier("banner")
            Text(say("不靠快捷指令，正在用手机时也看得到。只有查得到主人的号码才有。点一下，在苹果那一页里把两个 Caller Facts 都打开。第一次要等几分钟。", "Works without the shortcut, also while you use the phone. Only for numbers whose owner is known. Tap, then switch on both Caller Facts lists on Apple's page. The first time takes a few minutes.")).font(.system(size: 15)).padding(.vertical, 10)
            row(say("响铃时上网查主人", "Look up the owner online"), model.online ? say("开", "On") : say("关", "Off")) { model.online.toggle() }
                .accessibilityIdentifier("online")
            Text(say("手机里认不出的号码，会发给搜索服务 Parallel 和苹果地图，只发号码。最多等 2.5 秒。", "If this phone does not know a number, it asks the search service Parallel and Apple Maps. Only the number is sent. The card waits 2.5 seconds at most.")).font(.system(size: 15)).padding(.vertical, 10)
            row(say("跟通讯录比号码", "Compare with my contacts"), model.contacts ? say("开", "On") : say("关", "Off")) { model.switchContacts() }
                .accessibilityIdentifier("contacts")
            Text(model.refused ? say("手机没给权限。到「设置」里的「App」找到 Caller Facts，打开「通讯录」。", "Not allowed yet. Open Settings, Apps, Caller Facts, Contacts.") : say("陌生号码紧挨着你存过的号码时，卡片会写出来：常常是同一个单位的另一条线。只在手机里比，不外传。", "Tells you when an unknown number is next to one you have saved: often another line of the same office. Compared on this phone only.")).font(.system(size: 15)).padding(.vertical, 10)
            row(say("40 秒后自己收起", "Close after 40 seconds"), model.selfClosing ? say("开", "On") : say("关", "Off")) { model.selfClosing.toggle() }
                .accessibilityIdentifier("selfClosing")
            Text(say("打开后不用点 Done。还在试：万一来电时不弹卡片，关掉它就好。", "No need to tap Done. Experimental: if cards stop showing up, turn this off.")).font(.system(size: 15)).padding(.vertical, 10)
        }
    }

    private var banner: String {
        switch model.banner {
        case .off: say("关", "Off")
        case .half: say("只开了一个", "One of two")
        case .on: say("开", "On")
        case .loading: say("正在装", "Loading")
        case .failed(let why): say("出错：\(why)", "Error: \(why)")
        }
    }

    private var data: some View {
        VStack(alignment: .leading, spacing: 0) {
            title(say("资料", "Data"))
            if let list = model.list {
                let day = list.until.formatted(.dateTime.month().day().locale(Locale(identifier: model.english ? "en_CA" : "zh_CN")))
                Text(say("骚扰投诉更新到 \(day)，\(list.count.formatted()) 条，存在手机里。", "\(list.count.formatted()) complaints, up to \(day), stored on this phone.")).font(.system(size: 15)).padding(.vertical, 10)
            }
            if let known = Library.known {
                Text(say("认得 \(known.formatted()) 个号码的主人或网页：公开地图、政府名单、店家自己的网站。都在手机里查，不用上网。", "Recognizes \(known.formatted()) numbers from public maps, public registers and company websites. All on this phone, no connection needed.")).font(.system(size: 15)).padding(.bottom, 10)
            }
            if let problem = model.problem { Text(problem).font(.system(size: 15, weight: .semibold)).padding(.bottom, 10) }
            Button(model.updating ? say("正在更新", "Updating") : say("现在更新", "Update now")) { Task { await model.update(force: true) } }
                .font(.system(size: 15, weight: .semibold)).underline().disabled(model.updating)
        }
    }

    private func title(_ text: String) -> some View {
        VStack(alignment: .leading, spacing: 6) { Text(text).font(.system(size: 19, weight: .black)); Rectangle().frame(height: 5) }
    }

    private func row(_ left: String, _ right: String, _ below: String = "", _ action: @escaping () -> Void) -> some View {
        Button(action: action) {
            VStack(spacing: 0) {
                HStack(alignment: .firstTextBaseline) {
                    VStack(alignment: .leading, spacing: 2) {
                        Text(left).font(.system(size: 16, weight: .bold)).lineLimit(1).minimumScaleFactor(0.7)
                        if !below.isEmpty { Text(below).font(.system(size: 14, weight: .medium)).lineLimit(5).multilineTextAlignment(.leading) }
                    }
                    Spacer(minLength: 10)
                    Text(right).font(.system(size: 15, weight: .medium)).lineLimit(1)
                }
                .padding(.vertical, 10)
                Rectangle().frame(height: 0.7)
            }
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
    }
}
