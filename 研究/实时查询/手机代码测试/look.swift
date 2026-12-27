import MapKit
import UIKit
@main struct Test {
    static func line(_ a: Lookup.Answer) -> String {
        switch a.online {
        case .web(let t): return "web \(t.name ?? "-") from \(t.host ?? "-") own \(t.own) sites \(t.sites)"
        case .map(let n): return "map \(n)"
        case .failed: return "failed"
        case .asking: return "asking"
        }
    }
    @MainActor static func main() async throws {
        let a = CommandLine.arguments, what = a[1]
        if what == "ask" {      // ask NUMBER wait name pictureWait works
            stubMap = (Double(a[3])!, a[4] == "-" ? nil : a[4], Double(a[5])!, a[6] == "1")
            let clock = ContinuousClock.now, got = await Lookup.ask(a[2])
            print(a[7], "|", line(got), "| map picture", got.map != nil, "|", String(format: "%.2f", got.seconds), "s, seen from outside", String(format: "%.2f", (ContinuousClock.now - clock) / .seconds(1)))
        }
        if what == "ring" {
            for t in a.dropFirst(2) {
                guard let s = try await Ringing.answer(t) else { print(t, "no card"); continue }
                print(s.title, "|", s.card.headline, "|", s.card.note, "|", s.card.rows.map { "\($0.label) \($0.value) \($0.times)" }.joined(separator: " · "))
            }
            print(CallLog.load().rings.map { "\($0.text) took \(String(format: "%.2f", $0.took ?? -1)) look \($0.look?.rawValue ?? "none")" })
        }
        if what == "self" { await SelfCheck.run(); print(try String(contentsOf: URL.documentsDirectory.appending(path: "check.txt"), encoding: .utf8)) }
        if what == "home" {
            let m = HomeModel(); m.reload()
            for t in a.dropFirst(2) {
                m.typed = t; print("typed", t, "->", m.card?.headline ?? "none", "|", m.card?.rows.first.map { $0.label + " " + $0.value } ?? "")
                try await Task.sleep(for: .seconds(1.6)); print("   then ->", m.card?.headline ?? "none", "|", m.card?.rows.first.map { $0.label + " " + $0.value } ?? "", "| map", m.map != nil)
            }
            m.online = false; print("switched off ->", m.card?.headline ?? "none", "|", m.card?.rows.first.map { $0.label + " " + $0.value } ?? ""); m.online = true
        }
    }
}
