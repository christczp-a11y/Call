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
            try compare()
            try draw()
            try await update()
        } catch { check("no error: \(error)", false) }
        log += "CHECK done\n"
        try? log.write(to: documents.appending(path: "check.txt"), atomically: true, encoding: .utf8)
    }

    /// The notices of a few calls, in the order in which a phone sends them.
    private static func ringing() throws {
        UserDefaults.standard.removeObject(forKey: "english")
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

    /// The same calls and the same day as in the reference program.
    private static func compare() throws {
        let list = try Complaints(data: Data(contentsOf: Library.folder.appending(path: "complaints.bin"))), now = Date(timeIntervalSince1970: 1_798_481_100)
        let names = try NameList(file: Library.folder.appending(path: "names.bin")), world = try World(folder: Library.folder.appending(path: "world"))
        let facts = try [false, true].map { try NumberFacts(folder: Library.folder, complaints: list, today: 2553, english: $0) }
        let lines = try String(contentsOf: documents.appending(path: "cases.tsv"), encoding: .utf8).split(separator: "\n")
        var wrong = 0, clocks = 0, tallest = (CGFloat(0), "")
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
                let height = UIHostingController(rootView: SystemCard(card: c, english: f[0] == "1")).sizeThatFits(in: CGSize(width: 411, height: 2000)).height
                if height > tallest.0 { tallest = (height, "\(c.headline), \(c.note)") }
            } else { out += "none" }
            if out == f[4] { continue }
            if kind.hasPrefix("abroad"), out.split(separator: "|").count == f[4].split(separator: "|").count, zip(out.split(separator: "|"), f[4].split(separator: "|")).filter({ $0 != $1 }).count == 1 { clocks += 1; log += "CLOCK \(out)\n      \(f[4])\n"; continue }
            wrong += 1
            if wrong <= 5 { log += "APP \(out)\nREF \(f[4])\n" }
        }
        check("\(lines.count) cards equal to the reference program, \(wrong) different, \(clocks) with another clock", wrong == 0 && clocks < 5 && lines.count > 500)
        check("the tallest of these cards is \(tallest.0) points: \(tallest.1)", tallest.0 > 60 && tallest.0 <= SystemCard.room)
    }

    /// Pictures to look at. The height counts: what does not fit ends up under the system's "Done" button.
    private static func draw() throws {
        let folder = documents.appending(path: "cards"), facts = try [false, true].map { try Analyst(english: $0) }
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        let texts = ["(236) 709-0043", "(217) 863-7204", "(604) 228-1533", "(604) 646-9999", "(604) 717-3321", "(833) 977-8287", "(604) 555-0142", "(888) 920-4401", "(876) 555-0123", "+44 20 7946 0958", "+222 45 25 10 10",
                     "No Caller ID", "Unknown", "Mom", "(604) 681-0137", "(672) 255-0137", "(855) 433-0137", "911", "(604) 875-4111\nLikely Spam"]
        for english in [false, true] {
            for (i, text) in texts.enumerated() where !english || i % 2 == 0 {
                let now = Date(timeIntervalSince1970: 1_798_481_100), card = facts[english ? 1 : 0].card(Caller.read(text), now: now, calls: i == 1 ? 3 : 1, today: i == 1 ? 2 : 1)
                let picture = ImageRenderer(content: SystemCard(card: card, english: english).frame(width: 411).background(Color(white: 0.66)))
                picture.scale = 2
                guard let image = picture.uiImage, let png = image.pngData() else { check("picture of \(text)", false); continue }
                try png.write(to: folder.appending(path: String(format: "%@%02d.png", english ? "en" : "zh", i + 1)))
                if image.size.height > SystemCard.room || image.size.height < 60 { check("height of \(text): \(image.size.height)", false) }
                log += "CARD \(english ? "en" : "zh") \(Int(image.size.height)) pt | \(card.headline) | \(card.note) | \(card.blank) | \(card.rows.map { "\($0.label) \($0.value) \($0.times)" }.joined(separator: " · "))\n"
            }
        }
    }

    private static func update() async throws {
        let before = try Library.complaints(), new = try await Updater.shared.run(), after = try Library.complaints()
        check("update: \(before.count) complaints until \(before.published), \(new) new, now \(after.count) until \(after.published)", after.published >= before.published && after.count >= before.count - 2000)
        let twice = try await Updater.shared.run()
        check("asking again brings \(twice) new", twice == 0)
    }
}
#endif
