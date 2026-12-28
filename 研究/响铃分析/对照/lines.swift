import Foundation
// The lines for Apple's own call banner. Usage: r PACK. Every number once, in rising order, and never a word that differs from the card's owner.
let folder = URL(fileURLWithPath: CommandLine.arguments[1]), list = try Complaints(data: Data(contentsOf: folder.appendingPathComponent("complaints.bin"))), names = try NameList(file: folder.appendingPathComponent("names.bin"))
let facts = try NumberFacts(folder: folder, complaints: list, today: 2553, english: true, home: ["BC"])
for part in BannerLines.Part.allCases {
    let lines = try BannerLines(folder: folder, english: true); var last: Int64 = 0, n = 0, warned = 0, longest = "", wrong = 0, seen = 0, out: [String] = []; let start = Date()
    lines.each(part) { number, line in
        precondition(number > last, "order"); last = number; n += 1
        if line.hasPrefix("Often faked") || line.hasPrefix("May be") || line.hasPrefix("Never") || line.hasPrefix("Not really") { warned += 1 }
        if line.utf8.count > longest.utf8.count { longest = line }
        precondition(!line.isEmpty && !line.lowercased().contains("likely spam"), line)
        if n % 97 == 0 { out.append("\(number)\t\(line)") }
    }
    let took = Date().timeIntervalSince(start)
    for o in out {
        let f = o.split(separator: "\t").map(String.init), digits = String(f[0].dropFirst()); seen += 1
        let card = facts.card(for: Caller.read(digits), names: names, world: { nil })!
        if !f[1].hasSuffix("…"), !f[1].contains(card.headline.replacingOccurrences(of: "Number faking ", with: "")) { wrong += 1; if wrong <= 5 { print("DIFFERENT", f[1], "|", card.headline) } }
    }
    print(part.rawValue, n, "lines,", warned, "with a warning,", String(format: "%.1f s", took), "|", seen, "compared with the card,", wrong, "different | longest:", longest.count, longest)
    print(out.enumerated().filter { $0.offset % (out.count / 8) == 0 }.map { $0.element.split(separator: "\t")[1] }.joined(separator: " ; "))
}
let zh = try BannerLines(folder: folder, english: false); var k = 0
zh.each(.tollFree) { _, l in if l.contains("（") || l.contains("：") { k += 1; if k % 400 == 1 { print(l) } } }
var peak = ""; if let s = try? String(contentsOfFile: "/proc/self/status", encoding: .utf8) { peak = s.split(separator: "\n").filter { $0.hasPrefix("RssAnon") || $0.hasPrefix("VmHWM") }.joined(separator: " ") }; print(peak)
