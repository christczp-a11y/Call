import Foundation
// Reads the stored answers: one JSON object per line with the number, the milliseconds and the text the service sent.
for file in CommandLine.arguments.dropFirst() {
    for line in try! String(contentsOfFile: file, encoding: .utf8).split(separator: "\n") {
        let o = try! JSONSerialization.jsonObject(with: Data(line.utf8)) as! [String: Any], n = o["n"] as! String
        guard let pages = WebTrace.pages(inside: o["t"] as! String) else { print(n, "UNREADABLE"); continue }
        let t = WebTrace.read(n, pages)
        print([n, t.name ?? "-", t.host ?? "-", t.own ? "own" : "-", "\(t.sites)", t.reported.map { $0 + " \(t.reports)" } ?? "-"].joined(separator: "\t"))
    }
}
