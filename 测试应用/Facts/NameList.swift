import Foundation

/// Who holds a number: names from the map, from public government lists, and from companies' own websites. Made by book.py.
///
/// "BOK2", then UInt32: numbers, six-digit beginnings, checkpoints, bytes of text. Then, one after the other:
/// UInt32 per beginning, sorted; UInt32 first number of each beginning, and one more; UInt32 where the text of every 32nd number starts; UInt16 last four digits; UInt8 source and flags; UInt8 length of the text;
/// 255 pieces of 8 bytes and their 255 lengths; the text. One byte of text stands for a piece of up to eight letters, 255 for the letter that follows.
struct NameList {
    enum Source: UInt8 {
        case map, mapCopied, register, directory
        /// The company's own website prints the number.
        case site
        /// Some website prints the number and does not say clearly whose it is.
        case seen
        /// Police, banks and government: criminals show exactly these numbers, so the card must not vouch for the caller.
        var copied: Bool { self == .mapCopied || self == .directory }
    }
    struct Entry: Equatable {
        let name: String, source: Source
        /// The website that prints the number.
        var site = ""
        /// The owner has a public Facebook page with this number on it.
        var page = false
    }
    /// How many numbers it knows.
    let count: Int
    private let data: Data, heads: Int, checks: Int
    /// Where each part of the file starts.
    private let starts: Int, marks: Int, last: Int, flags: Int, lengths: Int, pieces: Int, text: Int

    init(file: URL) throws {
        data = try Data(contentsOf: file, options: .alwaysMapped)
        let head = data.withUnsafeBytes { raw in (0..<5).map { raw.count < 20 ? 0 : Int(UInt32(littleEndian: raw.loadUnaligned(fromByteOffset: $0 * 4, as: UInt32.self))) } }
        guard head[0] == 0x324B_4F42 else { throw CocoaError(.fileReadCorruptFile) }
        (count, heads, checks) = (head[1], head[2], head[3])
        starts = 20 + heads * 4; marks = starts + (heads + 1) * 4; last = marks + checks * 4; flags = last + count * 2
        lengths = flags + count; pieces = lengths + count; text = pieces + 255 * 9
        guard data.count == text + head[4] else { throw CocoaError(.fileReadCorruptFile) }
    }

    func entry(for digits: String) -> Entry? {
        guard digits.utf8.count == 10, let key = Int(digits) else { return nil }
        return data.withUnsafeBytes { raw in
            func four(_ at: Int) -> Int { Int(UInt32(littleEndian: raw.loadUnaligned(fromByteOffset: at, as: UInt32.self))) }
            func two(_ at: Int) -> Int { Int(UInt16(littleEndian: raw.loadUnaligned(fromByteOffset: at, as: UInt16.self))) }
            guard let h = find(key / 10_000, in: 0..<heads, { four(20 + $0 * 4) }) else { return nil }
            let first: Int = four(starts + h * 4), after: Int = four(starts + h * 4 + 4)
            guard let i = find(key % 10_000, in: first..<after, { two(last + $0 * 2) }) else { return nil }
            let block: Int = i / 32
            var at: Int = text + four(marks + block * 4)
            for k in (block * 32)..<i { at += Int(raw[lengths + k]) }
            return owner(raw, i, at)
        }
    }

    /// Every number in rising order with its owner, of those whose first six digits `wanted` lets through.
    func each(_ wanted: (Int) -> Bool, _ body: (Int, Entry) -> Void) {
        data.withUnsafeBytes { raw in
            func four(_ at: Int) -> Int { Int(UInt32(littleEndian: raw.loadUnaligned(fromByteOffset: at, as: UInt32.self))) }
            for h in 0..<heads {
                let head: Int = four(20 + h * 4), first: Int = four(starts + h * 4), after: Int = four(starts + h * 4 + 4)
                guard wanted(head), first < after else { continue }
                var at: Int = text + four(marks + first / 32 * 4)
                for k in (first / 32 * 32)..<first { at += Int(raw[lengths + k]) }
                for i in first..<after {
                    body(head * 10_000 + Int(UInt16(littleEndian: raw.loadUnaligned(fromByteOffset: last + i * 2, as: UInt16.self))), owner(raw, i, at))
                    at += Int(raw[lengths + i])
                }
            }
        }
    }

    /// The text of the number in place `i`, which starts at `start`.
    private func owner(_ raw: UnsafeRawBufferPointer, _ i: Int, _ start: Int) -> Entry {
        var at = start, out: [UInt8] = []
        let end = at + Int(raw[lengths + i])
        while at < end {
            let c = Int(raw[at])
            if c == 255 { out.append(raw[at + 1]); at += 2; continue }
            let from: Int = pieces + c * 8, size: Int = Int(raw[pieces + 2040 + c])      // 2040 = 255 pieces of 8 bytes
            out.append(contentsOf: raw[from..<(from + size)])
            at += 1
        }
        let source = Source(rawValue: raw[flags + i] & 7) ?? .map, parts = String(decoding: out, as: UTF8.self).split(separator: "\t", omittingEmptySubsequences: false).map(String.init)
        let second: String = parts.count > 1 ? parts[1] : "", page: Bool = raw[flags + i] & 8 != 0
        return source == .seen ? Entry(name: "", source: source, site: parts[0], page: page) : Entry(name: parts[0], source: source, site: second, page: page)
    }
}

/// A plain set of numbers, about one byte each. Made by book.py as well: "NUM1", then UInt32 numbers, beginnings, bytes; the beginnings; where each one's steps start; the steps from one number to the next.
struct NumberSet {
    private let data: Data, heads: Int

    init(file: URL) throws {
        data = try Data(contentsOf: file, options: .alwaysMapped)
        let head = data.withUnsafeBytes { raw in (0..<4).map { raw.count < 16 ? 0 : Int(UInt32(littleEndian: raw.loadUnaligned(fromByteOffset: $0 * 4, as: UInt32.self))) } }
        guard head[0] == 0x314D_554E, data.count == 16 + (head[2] * 2 + 1) * 4 + head[3] else { throw CocoaError(.fileReadCorruptFile) }
        heads = head[2]
    }

    func contains(_ digits: String) -> Bool {
        guard digits.utf8.count == 10, let key = Int(digits) else { return false }
        return data.withUnsafeBytes { raw in
            func four(_ at: Int) -> Int { Int(UInt32(littleEndian: raw.loadUnaligned(fromByteOffset: at, as: UInt32.self))) }
            guard let h = find(key / 10_000, in: 0..<heads, { four(16 + $0 * 4) }) else { return false }
            let steps = 16 + (heads * 2 + 1) * 4, starts = 16 + heads * 4, end = steps + four(starts + h * 4 + 4)
            var at = steps + four(starts + h * 4), number = -1
            while at < end, number < key % 10_000 {
                if raw[at] < 255 { number += Int(raw[at]) + 1; at += 1 } else { number += Int(UInt16(littleEndian: raw.loadUnaligned(fromByteOffset: at + 1, as: UInt16.self))) + 1; at += 3 }
            }
            return number == key % 10_000
        }
    }
}

/// The place of `key` in a sorted row of numbers.
private func find(_ key: Int, in range: Range<Int>, _ number: (Int) -> Int) -> Int? {
    var lo = range.lowerBound, hi = range.upperBound
    while lo < hi { let mid = (lo + hi) / 2; if number(mid) < key { lo = mid + 1 } else { hi = mid } }
    return lo < range.upperBound && number(lo) == key ? lo : nil
}
