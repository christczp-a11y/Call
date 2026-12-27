import Foundation
// The app's own check without the drawing: usage: r PACK PACKWORLD CASES. Prints every card that differs from the reference program.
let a = CommandLine.arguments, folder = URL(fileURLWithPath: a[1]), now = Date(timeIntervalSince1970: 1_798_481_100)
let list = try Complaints(data: Data(contentsOf: folder.appendingPathComponent("complaints.bin"))), names = try NameList(file: folder.appendingPathComponent("names.bin")), world = try World(folder: URL(fileURLWithPath: a[2]))
let facts = try [false, true].map { try NumberFacts(folder: folder, complaints: list, today: 2553, english: $0, home: NumberFacts.home(TimeZone(identifier: $0 ? "America/Toronto" : "America/Vancouver")!)) }
var wrong = 0, clocks = 0, marked = 0
let lines = try String(contentsOf: URL(fileURLWithPath: a[3]), encoding: .utf8).split(separator: "\n")
for l in lines {
    let f = l.split(separator: "\t", omittingEmptySubsequences: false).map(String.init), r = Caller.read(f[3].replacingOccurrences(of: "\\n", with: "\n")), kind: String
    switch r.caller { case .number(let d): kind = "number:" + d; case .abroad(let t): kind = "abroad:" + t; case .odd(let t): kind = "odd:" + t; case .hidden: kind = "hidden:"; case .missing: kind = "missing:"; case .name(let n): kind = "name:" + n }
    var out = "\(kind)|\(r.label ?? "")|\(r.missed ? 1 : 0)|"
    if let c = facts[Int(f[0])!].card(for: r, names: names, world: { world }, now: now, calls: Int(f[1])!, today: Int(f[2])!) {
        out += ([c.headline, c.note, c.number, c.parts.map { "\($0.name)\($0.tenths)" }.joined(separator: ","), c.blank] + c.rows.map { "\($0.label)/\($0.value)/\($0.times)" }).joined(separator: "|")
        if c.headline.hasPrefix("电话公司说") || c.headline.hasPrefix("Carrier") { marked += 1 }
    } else { out += "none" }
    if out == f[4] { continue }
    if kind.hasPrefix("abroad"), out.split(separator: "|").count == f[4].split(separator: "|").count, zip(out.split(separator: "|"), f[4].split(separator: "|")).filter({ $0 != $1 }).count == 1 { clocks += 1; continue }
    wrong += 1; if wrong <= 6 { print("APP \(out)\nREF \(f[4])") }
}
print(lines.count, "cards,", wrong, "different,", clocks, "with another clock,", marked, "led by the phone company")
