import Foundation

/// Names from the map and from public government lists, sorted by number: UInt64 count, UInt64 numbers, UInt32 offsets (one more than the numbers), UInt8 flags, UTF-8 text.
struct NameList {
    enum Source: UInt8 {
        case map, mapCopied, register, directory
        /// Police, banks and government: criminals show exactly these numbers, so the card must not vouch for the caller.
        var copied: Bool { self == .mapCopied || self == .directory }
    }
    struct Entry: Equatable { let name: String; let source: Source }
    private let data: Data, count: Int

    init(file: URL) throws {
        data = try Data(contentsOf: file, options: .alwaysMapped)
        count = data.withUnsafeBytes { Int(UInt64(littleEndian: $0.loadUnaligned(as: UInt64.self))) }
    }

    func entry(for digits: String) -> Entry? {
        guard digits.count == 10, let key = UInt64(digits) else { return nil }
        return data.withUnsafeBytes { raw in
            func number(_ i: Int) -> UInt64 { UInt64(littleEndian: raw.loadUnaligned(fromByteOffset: 8 + i * 8, as: UInt64.self)) }
            var lo = 0, hi = count
            while lo < hi { let mid = (lo + hi) / 2; if number(mid) < key { lo = mid + 1 } else { hi = mid } }
            guard lo < count, number(lo) == key else { return nil }
            let offsets = 8 + count * 8, flags = offsets + (count + 1) * 4, text = flags + count
            func offset(_ i: Int) -> Int { Int(UInt32(littleEndian: raw.loadUnaligned(fromByteOffset: offsets + i * 4, as: UInt32.self))) }
            return Entry(name: String(decoding: UnsafeRawBufferPointer(rebasing: raw[(text + offset(lo))..<(text + offset(lo + 1))]), as: UTF8.self), source: Source(rawValue: raw[flags + lo]) ?? .map)
        }
    }
}
