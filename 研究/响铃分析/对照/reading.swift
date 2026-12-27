import Foundation
// Reads "language<TAB>calls<TAB>today<TAB>notification text with \n for line breaks" and prints what it understood and the card.
let a = CommandLine.arguments, folder = URL(fileURLWithPath: a[1]), now = Date(timeIntervalSince1970: Double(a[4])!), list = try Complaints(data: Data(contentsOf: folder.appendingPathComponent("complaints.bin")))
let names = try NameList(file: folder.appendingPathComponent("names.bin")), world = try World(folder: URL(fileURLWithPath: a[2])), day = Int(a[3])!
let zh = try NumberFacts(folder: folder, complaints: list, today: day), en = try NumberFacts(folder: folder, complaints: list, today: day, english: true); var out = ""
while let l = readLine() {
    let f = l.split(separator: "\t", maxSplits: 3, omittingEmptySubsequences: false).map(String.init), r = Caller.read(f[3].replacingOccurrences(of: "\\n", with: "\n")), k: String
    switch r.caller { case .number(let d): k = "number:" + d; case .abroad(let t): k = "abroad:" + t; case .odd(let t): k = "odd:" + t; case .hidden: k = "hidden:"; case .missing: k = "missing:"; case .name(let n): k = "name:" + n }
    out += "\(k)|\(r.label ?? "")|\(r.missed ? 1 : 0)"
    if case .number = r.caller { out += "\n"; continue }
    guard let c = (f[0] == "en" ? en : zh).card(for: r, names: names, world: { world }, now: now, calls: Int(f[1])!, today: Int(f[2])!) else { out += "|none\n"; continue }
    out += "|" + ([c.headline, c.note, c.number, c.blank] + c.rows.map { "\($0.label)/\($0.value)/\($0.times)" }).joined(separator: "|") + "\n"
}
FileHandle.standardOutput.write(out.data(using: .utf8)!)
