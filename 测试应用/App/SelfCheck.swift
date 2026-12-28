#if targetEnvironment(simulator)
import SwiftUI

/// Runs on the build machine only. Compares the cards with those of the reference program (Documents/cases.tsv), plays the notices of a few calls,
/// fetches the newest complaints, draws cards to Documents/cards, and writes one line per check to Documents/check.txt.
@MainActor
enum SelfCheck {
    private static var log = ""
    private static let documents = URL.documentsDirectory

    private static func check(_ name: String, _ ok: Bool) { log += "CHECK \(ok ? "ok" : "FAILED") \(name)\n" }

    static func run() async {
        guard !FileManager.default.fileExists(atPath: documents.appending(path: "check.txt").path) else { return }
        do {
            try ringing()
            try page()
            try personal()
            abroad()
            try compare()
            try banner()
            try draw()
            try await update()
            try await look()
        } catch { check("no error: \(error)", false) }
        log += "CHECK done\n"
        try? log.write(to: documents.appending(path: "check.txt"), atomically: true, encoding: .utf8)
    }

    /// The notices of a few calls, in the order in which a phone sends them.
    private static func ringing() throws {
        Language.english = false
        defer { Language.english = true }
        var empty = CallLog()
        empty.clear(); empty.save()
        let start = Date(timeIntervalSince1970: 1_798_480_800)       // 28 December 2026, 10:00 in Vancouver
        struct NothingShown: Error { let text: String }
        func quiet(_ text: String, _ after: Double) throws -> Bool { try Ringing.show(text, at: start.addingTimeInterval(after)) == nil }
        func ring(_ text: String, _ after: Double) throws -> Ringing.Shown {
            guard let shown = try Ringing.show(text, at: start.addingTimeInterval(after)) else { throw NothingShown(text: text) }
            return shown
        }
        let clock = ContinuousClock.now, a = try ring("(236) 709-0043", 0), first = (ContinuousClock.now - clock) / .milliseconds(1)
        check("first card \(a.title): \(a.card.headline), \(String(format: "%.0f", first)) ms", a.card.number == "(236) 709-0043" && a.card.showsParts)
        _ = try ring("(236) 709-0043", 5)
        check("second notice of the same ring is not a new call", CallLog.load().rings.count == 1)
        check("one call, one card: none when it is reported as missed", try quiet("British Columbia\nVancouver, BC, Canada\nMissed call", 40) && quiet("(236) 709-0043\nMissed call", 42) && CallLog.load().rings.count == 1)
        let r = try ring("(236) 709-0043", 44)
        check("the same number right after a missed call is a new call: \(r.card.rows.last?.value ?? "")", r.card.rows.last?.value == "今天第 2 次")
        let c = try ring("(236) 709-0043", 1800)
        check("third call today: \(c.card.rows.last?.value ?? "")", c.card.rows.last?.value == "今天第 3 次")
        check("a name gets no card, and is not kept", try quiet("Mom", 2400) && quiet("Mom\nMissed call", 2430) && CallLog.load().rings.count == 4 && CallLog.load().rings.last?.text == "")
        let f = try ring("No Caller ID", 3000)
        check("hidden number: \(f.card.headline)", f.card.headline == "对方藏了号码")
        let g = try ring("+86 10 6512 3456", 3600)
        check("abroad: \(g.card.headline), \(g.card.rows.map(\.value))", g.card.number == "+86 10 6512 3456" && !g.card.rows.isEmpty)
        let h = try ring("(604) 646-9999\nLikely Spam", 4200)
        check("label of the phone company goes first: \(h.card.headline), \(h.card.note)", h.card.rows.first?.value == "Likely Spam" && h.card.headline == "电话公司说可能是骚扰" && h.card.note == "光看号码：Burnaby RCMP")
        let e = try ring("(250) 555-0143\nMissed call", 4400)
        check("missed while the phone was off: \(e.title), \(e.card.headline)", e.title.hasPrefix("刚才没接的电话"))
        let i = try ring("Likely Fraud", 4500)
        check("label without a number: \(i.card.headline), \(i.card.note)", i.card.headline == "电话公司说可能是诈骗" && i.card.note == "通知里没有号码")
        check("time per card noted", CallLog.load().rings.allSatisfy { $0.took != nil || $0.key == nil })
        var again = [Double](), last = h
        for i in 0..<20 { let t = ContinuousClock.now; last = try ring("(604) 681-1\(100 + i)", 5000 + Double(i) * 60); again.append((ContinuousClock.now - t) / .milliseconds(1)) }
        check("other numbers of the same block: \(last.card.rows.first?.value ?? "")", last.card.rows.first?.value == "另外 19 个号码" && a.card.rows.allSatisfy { $0.label != "同号段打过你" })
        check("later cards \(String(format: "%.1f", again.sorted()[10])) ms", again.sorted()[10] < 300)
    }

    /// A phone in use shows the card on a page of the app: at once what the phone itself knows, then the same call with the web's answer. It is one call in the log.
    private static func page() throws {
        for english in [false, true] {
            Language.english = english
            let start = Date(timeIntervalSince1970: 1_798_500_000), text = english ? "(236) 709-0043" : "(672) 255-0137", before = CallLog.load().rings.count
            let first = try Ringing.show(text, at: start, asking: true), then = try Ringing.show(text, at: start, looked: Lookup.Answer(online: .web(WebTrace(reported: "whocallingyou.com")), seconds: 1.2))
            Language.english = true
            guard let first, let then else { check("page for \(text)", false); continue }
            let waits = first.card.rows.first?.value ?? "", brought = then.card.rows.first?.value ?? ""
            check("page at once: \(waits), then: \(brought)", waits == (english ? "Searching" : "正在查") && brought == (english ? "No owner found" : "没有网页写它是谁") && first.title == then.title && CallLog.load().rings.count == before + 1)
            let shown = UIHostingController(rootView: CardView(card: then.card, english: english, header: "Caller Facts").frame(width: 408)).sizeThatFits(in: CGSize(width: 408, height: 2000)).height
            check("the card on the page is \(shown) points high", shown > 100 && shown < 600)
        }
    }

    /// What the owner of the phone says goes first; a saved number close by is named; and tables that have grown old accuse nobody.
    private static func personal() throws {
        Language.english = false
        defer { Language.english = true }
        let start = Date(timeIntervalSince1970: 1_798_600_000), text = "(236) 709-0043", key = "+12367090043"
        func ring(_ after: Double, _ label: String = "") throws -> NumberFacts.Card? { try Ringing.show(text + label, at: start.addingTimeInterval(after))?.card }
        let before = try ring(0)
        Marks.set(.normal, key)
        check("a marked number is not sent to the web again", try Analyst(english: true).question(Caller.read(text)) == nil)
        let normal = try ring(100), labelled = try ring(200, "\nLikely Spam"), score = Marks.load().score
        check("marked normal: \(before?.headline ?? "") → \(normal?.headline ?? "")", before?.accused == true && normal?.headline == "你标过：正常" && normal?.accused == false && normal?.showsParts == false && labelled?.headline == "你标过：正常")
        check("the exam on this phone: \(score)", score == (1, 1, 0, 0))
        Marks.set(.spam, key)
        let spam = try ring(300)
        Marks.set(nil, key)
        let again = try ring(400)
        check("marked spam, and taken back: \(spam?.headline ?? "")", spam?.headline == "你标过：骚扰" && spam?.accused == true && again?.headline == before?.headline && Marks.load().all.isEmpty)
        let list = try Complaints(data: Data(contentsOf: Library.folder.appending(path: "complaints.bin")))
        func facts(_ later: Int) throws -> NumberFacts { try NumberFacts(folder: Library.folder, complaints: list, today: 2553 + later, home: ["BC"]) }
        let now = try facts(0), saved = Saved(names: ["6048754111": "Vancouver General"]), other = "6048754188", near = now.card(other, near: saved.near(other)), alone = now.card(other)
        check("next to a saved number: \(near?.rows.first?.value ?? "")", near?.rows.first?.label == "紧挨你存的号码" && near?.rows.first?.value == "Vancouver General" && near!.shop > alone!.shop && near!.spam <= alone!.spam && saved.near("6048754111") == nil)
        let soon = try facts(70), late = try facts(200)
        check("an area code that opens in February: \(soon.card("2733000137")?.headline ?? "")", now.card("2733000137")?.accused == true && soon.card("2733000137")?.accused == false && soon.asks("2733000137"))
        check("old tables accuse nobody: \(late.card("6045550142")?.headline ?? "")", soon.card("6045550142")?.accused == true && late.card("6045550142")?.accused == false && late.card("6045550142")?.showsParts == false)
    }

    /// The same ten digits in another country are another number: such a page names nobody.
    private static func abroad() {
        func name(_ digits: String, _ host: String, _ text: String, _ title: String = "Acme Pumps | Contact") -> String? { WebTrace.read(digits, [WebTrace.Page(host: host, path: "/contact", title: title, text: text)]).name }
        let spanish = "Líneas de atención en las ciudades: Bogotá (601) 580 2606. Con el soporte de los mejores por una cuenta. Medellín: ", english = "We are the pumps people for you and your home. Call us: "
        let ours = [name("6045905989", "acmepumps.com", english + "604-590-5989"), name("6045905989", "acmepumps.com", english + "604.590.5989"), name("6045905989", "acmepumps.com", spanish + "+1 604 590 5989"), name("6045905989", "acmepumps.ca", "604 590 5989"),
                    name("6045905989", "acmepumps.com", "12 Main St, Vancouver, BC V5Z 1M9 (604) 590 5989"), name("8005905989", "acmepumps.com", english + "800 590 5989"), name("8005905989", "acmepumps.com", spanish + "Houston, TX 77001 800-590-5989")]
        let theirs = [name("6045905989", "acmepumps.com", spanish + "(604) 590 5989"), name("6045905989", "acmepumps.com.co", english + "604-590-5989"), name("2363531234", "acmepumps.com", "Tel +84 236 353 1234"), name("8005905989", "acmepumps.com", spanish + "800 590 5989"),
                      name("8005905989", "acmepumps.com.mx", english + "(800) 590-5989"), name("8679431234", "acmepumps.com", "Best agency for you in Delhi and the region. Call 8679431234")]
        check("numbers of ours \(ours.map { $0 ?? "-" }), foreign \(theirs.map { $0 ?? "-" })", ours.allSatisfy { $0 == "Acme Pumps" } && theirs.allSatisfy { $0 == nil })
    }

    /// The lines for Apple's own call banner: every number once, in rising order, below what the system takes, in the words of the card, and never an accusation.
    private static func banner() throws {
        let folder = Library.folder, list = try Complaints(data: Data(contentsOf: folder.appending(path: "complaints.bin"))), names = try NameList(file: folder.appending(path: "names.bin"))
        let facts = try NumberFacts(folder: folder, complaints: list, today: 2553, english: true, home: ["BC"])
        for part in BannerLines.Part.allCases {
            var last: Int64 = 0, count = 0, order = true, accused = 0, some: [(number: String, line: String)] = []
            try BannerLines(folder: folder, english: true).each(part) { number, line in
                order = order && number > last && !line.isEmpty
                last = number; count += 1
                if line.contains("spam") && line.contains("ikely") { accused += 1 }
                if count % 97 == 0 { some.append((String(String(number).dropFirst()), line)) }
            }
            let wrong = some.filter { s in
                guard let card = facts.card(for: Caller.read(s.number), names: names, world: { nil }) else { return true }
                return !s.line.hasSuffix("…") && !s.line.contains(card.headline.replacingOccurrences(of: "Number faking ", with: ""))
            }
            check("banner, \(part.rawValue): \(count) lines, \(some.count) compared with the card, \(wrong.count) different \(wrong.prefix(3))", order && accused == 0 && count > 400_000 && count < 1_900_000 && wrong.isEmpty)
        }
    }

    /// The same calls and the same day as in the reference program.
    private static func compare() throws {
        let list = try Complaints(data: Data(contentsOf: Library.folder.appending(path: "complaints.bin"))), now = Date(timeIntervalSince1970: 1_798_481_100)
        let names = try NameList(file: Library.folder.appending(path: "names.bin")), world = try World(folder: Library.folder.appending(path: "world"))
        let facts = try [false, true].map { try NumberFacts(folder: Library.folder, complaints: list, today: 2553, english: $0, home: NumberFacts.home(TimeZone(identifier: $0 ? "America/Toronto" : "America/Vancouver")!)) }
        let lines = try String(contentsOf: documents.appending(path: "cases.tsv"), encoding: .utf8).split(separator: "\n")
        var wrong = 0, clocks = 0, unfair = 0, tallest = (CGFloat(0), "")
        for l in lines {
            let f = l.split(separator: "\t", omittingEmptySubsequences: false).map(String.init), r = Caller.read(f[3].replacingOccurrences(of: "\\n", with: "\n")), kind: String
            switch r.caller {
            case .number(let d): kind = "number:" + d
            case .abroad(let t): kind = "abroad:" + t
            case .odd(let t): kind = "odd:" + t
            case .hidden: kind = "hidden:"
            case .missing: kind = "missing:"
            case .name(let n): kind = "name:" + n
            }
            var out = "\(kind)|\(r.label ?? "")|\(r.missed ? 1 : 0)|"
            if let c = facts[Int(f[0])!].card(for: r, names: names, world: { world }, now: now, calls: Int(f[1])!, today: Int(f[2])!) {
                out += ([c.headline, c.note, c.number, c.parts.map { "\($0.name)\($0.tenths)" }.joined(separator: ","), c.blank] + c.rows.map { "\($0.label)/\($0.value)/\($0.times)" }).joined(separator: "|")
                if c.named, c.accused, c.parts.first?.kind != .fake { unfair += 1 }
                let height = UIHostingController(rootView: SystemCard(card: c, english: f[0] == "1")).sizeThatFits(in: CGSize(width: 411, height: 2000)).height
                if height > tallest.0 { tallest = (height, "\(c.headline), \(c.note)") }
            } else { out += "none" }
            if out == f[4] { continue }
            if kind.hasPrefix("abroad"), out.split(separator: "|").count == f[4].split(separator: "|").count, zip(out.split(separator: "|"), f[4].split(separator: "|")).filter({ $0 != $1 }).count == 1 { clocks += 1; log += "CLOCK \(out)\n      \(f[4])\n"; continue }
            wrong += 1
            if wrong <= 5 { log += "APP \(out)\nREF \(f[4])\n" }
        }
        check("\(lines.count) cards equal to the reference program, \(wrong) different, \(clocks) with another clock", wrong == 0 && clocks < 5 && lines.count > 500)
        check("no number with a known owner is called spam", unfair == 0)
        check("the tallest of these cards is \(tallest.0) points: \(tallest.1)", tallest.0 > 60 && tallest.0 <= SystemCard.room)
    }

    /// Draws one card to a file. The height counts: what does not fit ends up under the system's "Done" button.
    private static func picture(_ name: String, _ card: NumberFacts.Card, _ english: Bool = false, _ map: UIImage? = nil) throws {
        let renderer = ImageRenderer(content: SystemCard(card: card, english: english, map: map).frame(width: 411).background(Color(white: 0.66)))
        renderer.scale = 2
        guard let image = renderer.uiImage, let png = image.pngData() else { return check("picture \(name)", false) }
        try png.write(to: documents.appending(path: "cards/\(name).png"))
        if image.size.height > SystemCard.room || image.size.height < 60 { check("height of \(name): \(image.size.height)", false) }
        log += "CARD \(name) \(Int(image.size.height)) pt | \(card.headline) | \(card.note) | \(card.blank) | \(card.rows.map { "\($0.label) \($0.value) \($0.times)" }.joined(separator: " · "))\n"
    }

    private static func draw() throws {
        let folder = documents.appending(path: "cards"), facts = try [false, true].map { try Analyst(english: $0, home: [$0 ? "ON" : "BC"]) }, bare = try [false, true].map { try Analyst(english: $0, home: ["BC"], book: false) }
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        let texts = ["(236) 709-0043", "(217) 863-7204", "(604) 228-1533", "(604) 646-9999", "(604) 717-3321", "(833) 977-8287", "(604) 555-0142", "(888) 920-4401", "(876) 555-0123", "+44 20 7946 0958", "+222 45 25 10 10",
                     "No Caller ID", "Unknown", "Mom", "(604) 681-0137", "(672) 255-0137", "(855) 433-0137", "911", "(604) 875-4111\nLikely Spam",
                     // Call centres: next to a known one, on a rented line in a busy range, not quite sure, half spam, one that an organisation has announced, and what a phone company writes.
                     "(604) 674-9700", "(437) 291-0137", "(289) 370-0137", "(437) 524-0137", "(416) 900-4465", "(437) 291-0137\nSurvey", "(403) 238-0137", "(604) 564-0137"]
        for english in [false, true] {
            for (i, text) in texts.enumerated() where !english || i % 2 == 0 || i > 18 {
                let now = Date(timeIntervalSince1970: 1_798_481_100), card = facts[english ? 1 : 0].card(Caller.read(text), now: now, calls: i == 1 ? 3 : 1, today: i == 1 ? 2 : 1)
                try picture(String(format: "%@%02d", english ? "en" : "zh", i + 1), card, english)
            }
            // What the web can bring: the owner's own site, somebody else's page with a long name, a page without a name, nobody, a site that counts reports, an owner and such a site at once, no answer, a borrowed name, and names that come with a map.
            let own = WebTrace(name: "PiShop.ca", host: "pishop.ca", own: true, sites: 3), other = WebTrace(name: "Fédération des maisons d'hébergement pour…", host: "trouverunentrepreneur.com", sites: 1)
            let grey = UIGraphicsImageRenderer(size: Lookup.mapSize).image { UIColor(white: 0.8, alpha: 1).setFill(); $0.fill(CGRect(origin: .zero, size: Lookup.mapSize)) }
            let answers: [(String, NumberFacts.Online, UIImage?)] = [("own", .web(own), nil), ("other", .web(other), nil), ("page", .web(WebTrace(host: "saint-camille.ca", sites: 1)), nil), ("nobody", .web(WebTrace(reported: "whocallingyou.com")), nil), ("blamed", .web(WebTrace(reported: "reportedcalls.com", reports: 902)), nil),
                                                                    ("doubted", .web(WebTrace(name: "Maple Street Dental", host: "maplestreetdental.example", own: true, sites: 1, reported: "reportedcalls.com", reports: 60)), nil),
                                                                    ("failed", .failed, nil), ("borrowed", .web(WebTrace(name: "Microsoft Support", host: "microsoft-help-desk.com", own: true, sites: 1)), nil),
                                                                    ("map", .map("Eagleson Place Physiotherapy and Sports Clinic"), grey), ("bank", .map("RBC Royal Bank"), grey)]
            for (name, online, map) in answers {
                for label in ["", "\nLikely Spam"] {
                    let card = bare[english ? 1 : 0].card(Caller.read("(613) 663-4560" + label), calls: 2, today: 2, online: online)
                    try picture((english ? "en-" : "zh-") + name + (label.isEmpty ? "" : "-label"), card, english, map)
                }
            }
        }
    }

    private static func update() async throws {
        let before = try Library.complaints(), new = try await Updater.shared.run(), after = try Library.complaints()
        check("update: \(before.count) complaints until \(before.published), \(new) new, now \(after.count) until \(after.published)", after.published >= before.published && after.count >= before.count - 2000)
        let twice = try await Updater.shared.run()
        check("asking again brings \(twice) new", twice == 0)
    }

    /// Asks the real services the way a ring does. This machine shares its address with many others: a refusal is written down and is no fault of the app.
    private static func look() async throws {
        let full = try Analyst(english: false), analyst = try Analyst(english: false, home: nil, book: false)       // without the book, or its next edition knows these companies and nothing is left to ask
        check("the web is not asked about a known owner, an unused number or a hidden one", ["(604) 717-3321", "(604) 555-0142", "No Caller ID", "+44 20 7946 0958"].allSatisfy { full.question(Caller.read($0)) == nil })
        for (name, text) in [("web", "(613) 663-4560"), ("map", "(604) 267-9952"), ("nobody", "(236) 709-0043")] {
            let reading = Caller.read(text)
            guard let digits = analyst.question(reading) else { check("\(text) is worth asking", false); continue }
            let answer = await Lookup.ask(digits)
            log += "LOOK \(name) \(String(format: "%.2f", answer.seconds)) s, \(answer.online.look), picture of the map: \(answer.map != nil)\n"
            check("the look for \(name) ended in time", answer.seconds < Lookup.patience + 0.5)
            try picture("look-\(name)", analyst.card(reading, online: answer.online), false, answer.map)
        }
    }
}
#endif
