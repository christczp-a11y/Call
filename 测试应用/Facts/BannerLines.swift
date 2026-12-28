import Foundation

/// The one line Apple's own call banner can show about a number. The system gets all lines beforehand, so they stand there while the phone is in use too, and no shortcut has to run.
/// Only owners are named here, in the words of the card. Nothing is judged: whether a call smells of spam stays with the card, which has room to say why.
struct BannerLines {
    /// Apple takes about two million numbers from one list. The book holds more, so it is handed over in two.
    enum Part: String, CaseIterable {
        case canada, tollFree
        fileprivate static let free: Set<Int> = [800, 833, 844, 855, 866, 877, 888]
        func holds(_ area: Int) -> Bool { Self.free.contains(area) == (self == .tollFree) }
    }

    private let names: NameList, officials: [(number: Int, line: String)], english: Bool
    /// First six digits of every Canadian number that can be in use, and the American area codes. A name on a map does not help where nobody can hold the number: there the card says so.
    private let inUse: Set<Int>, american: Set<Int>

    init(folder: URL, english: Bool) throws {
        names = try NameList(file: folder.appendingPathComponent("names.bin"))
        officials = try NumberFacts.officials(folder).compactMap { digits, o in Int(digits).map { ($0, Self.line(o, english)) } }.sorted { $0.0 < $1.0 }
        self.english = english
        func lines(_ name: String) throws -> [Substring] { String(decoding: try Data(contentsOf: folder.appendingPathComponent(name)), as: UTF8.self).split(separator: "\n") }
        inUse = Set(try lines("prefixes.txt").compactMap { Int($0) })
        american = Set(try lines("areas.txt").compactMap { let f = $0.split(separator: "\t", omittingEmptySubsequences: false); return f[1] == "US" ? Int(f[0]) : nil })
    }

    private func used(_ prefix: Int) -> Bool { Part.free.contains(prefix / 1000) || american.contains(prefix / 1000) || inUse.contains(prefix) }

    /// Hands over the lines of one part in rising order, each number once, with the country code in front.
    func each(_ part: Part, _ body: (Int64, String) -> Void) {
        var rest = officials.filter { part.holds($0.number / 10_000_000) }[...]
        func give(_ number: Int, _ line: String) { body(10_000_000_000 + Int64(number), line) }
        names.each({ part.holds($0 / 1000) && used($0) }) { number, owner in
            while let next = rest.first, next.number <= number {
                give(next.number, next.line)
                rest.removeFirst()
                if next.number == number { return }
            }
            if let line = Self.line(owner, english) { give(number, line) }
        }
        for next in rest { give(next.number, next.line) }
    }

    /// What the card says about these owners. The warning goes first, because a banner cuts long lines at the end.
    private static func line(_ o: NumberFacts.Official, _ english: Bool) -> String {
        switch o.kind {
        case .calls: return o.name + (NumberFacts.Official.about[o.topic].map { english ? " (\($0.en))" : "（\($0.zh)）" } ?? "")
        case .line: return (english ? "May be faked: " : "可能是冒用：") + o.name
        case .copied: return (english ? "Often faked: " : "常被冒用：") + o.name
        case .never: return (english ? "Never calls from this: " : "从不用它打出：") + o.name
        case .fake: return (english ? "Not really: " : "冒充：") + o.name
        }
    }

    /// Nil where only a web page is known and not whose number it is.
    private static func line(_ e: NameList.Entry, _ english: Bool) -> String? {
        guard e.source != .seen, !e.name.isEmpty else { return nil }
        return (e.source.copied ? english ? "Often faked: " : "常被冒用：" : "") + (e.name.count > 70 ? e.name.prefix(69) + "…" : e.name)
    }
}
