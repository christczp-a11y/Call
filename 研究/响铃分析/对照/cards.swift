import Foundation
// Reads "number<TAB>name<TAB>calls<TAB>today<TAB>language" lines and prints each card as one line, to compare with the reference program.
let args = CommandLine.arguments, folder = URL(fileURLWithPath: args[1])
let t0 = Date(); let zh = try NumberFacts(folder: folder), names = try NameList(file: folder.appendingPathComponent("names.bin")); let first = zh.card("6046811828", listed: names.entry(for: "6046811828")); let cold = Date().timeIntervalSince(t0) * 1000
let en = try NumberFacts(folder: folder, english: true)
var out = "", n = 0; let t1 = Date()
while let l = readLine() {
    let f = l.split(separator: "\t", omittingEmptySubsequences: false).map(String.init); n += 1
    let side = f[4] == "en" ? en : zh
    guard let c = f[1] == "other" ? (NumberFacts.digits(f[0]) == nil ? side.other(f[0], calls: Int(f[2])!, today: Int(f[3])!) : nil) : side.card(f[0], listed: f[1] == "map" ? names.entry(for: f[0]) : nil, calls: Int(f[2])!, today: Int(f[3])!) else { out += "\(f[0]) none\n"; continue }
    out += ([c.number, c.headline, c.note, c.parts.map { "\($0.name)\($0.tenths)" }.joined(separator: ","), [c.spam, c.shop, c.person].map { String(format: "%.4f", $0) }.joined(separator: ","), c.showsParts ? "1" : "0"] + c.rows.map { "\($0.label)/\($0.value)/\($0.times)" }).joined(separator: "|") + "\n"
}
let each = Date().timeIntervalSince(t1) * 1000 / Double(max(n, 1))
FileHandle.standardOutput.write(out.data(using: .utf8)!)
FileHandle.standardError.write(String(format: "first card, tables opened from scratch: %.1f ms; each further card: %.3f ms; cards: %d\n", cold, each, n).data(using: .utf8)!)
