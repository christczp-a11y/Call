import Foundation
// Cards with what the web said: usage: online PACK ANSWERS.jsonl ... Prints headline, note, shares and rows.
let a = CommandLine.arguments, folder = URL(fileURLWithPath: a[1])
let list = try Complaints(data: Data(contentsOf: folder.appendingPathComponent("complaints.bin"))), names = try NameList(file: folder.appendingPathComponent("names.bin"))
let zh = try NumberFacts(folder: folder, complaints: list, today: 2553), en = try NumberFacts(folder: folder, complaints: list, today: 2553, english: true)
for file in a.dropFirst(2) { for line in try String(contentsOfFile: file, encoding: .utf8).split(separator: "\n") {
    let o = try JSONSerialization.jsonObject(with: Data(line.utf8)) as! [String: Any], n = o["n"] as! String
    guard let pages = WebTrace.pages(inside: o["t"] as! String) else { print(n, "UNREADABLE"); continue }
    let t = WebTrace.read(n, pages), entry = names.entry(for: n), asks = entry == nil && zh.asks(n)
    let before = zh.card(n, listed: entry)!, after = zh.card(n, listed: entry, online: asks ? .web(t) : nil)!, e = en.card(n, listed: entry, online: asks ? .web(t) : nil)!
    func show(_ c: NumberFacts.Card) -> String { "\(c.headline) | \(c.note) | " + c.parts.map { "\($0.tenths)" }.joined(separator: "/") + " | " + c.rows.map { "\($0.label) \($0.value) \($0.times)" }.joined(separator: " · ") }
    print(n, asks ? "ASKED" : "known", "\n   BEFORE", show(before), "\n   AFTER ", show(after), "\n   EN    ", show(e))
} }
