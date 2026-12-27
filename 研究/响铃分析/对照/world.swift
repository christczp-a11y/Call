import Foundation
let w = try World(folder: URL(fileURLWithPath: CommandLine.arguments[1])), now = Date(timeIntervalSince1970: Double(CommandLine.arguments[2])!)
var out = "", n = 0; let t = Date()
while let l = readLine() { let en = l.hasPrefix("e"), f = w.look(String(l.dropFirst()), now: now, english: en); n += 1; out += ([f.headline, f.note, f.foot] + f.rows.map { "\($0.0)/\($0.1)" }).joined(separator: "|") + "\n" }
FileHandle.standardOutput.write(out.data(using: .utf8)!); FileHandle.standardError.write("\(n) cards, \(Date().timeIntervalSince(t) * 1000 / Double(max(n, 1))) ms each\n".data(using: .utf8)!)
