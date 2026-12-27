import Foundation

/// Reads labels.bin: UInt32 count, then for each entry UInt64 number, UInt8 name length, UTF-8 name.
/// Entries are sorted by number, as the Call Directory API needs.
struct LabelStore {
    enum Failure: Error { case missing, damaged }
    private let data: Data
    let count: Int

    init(bundle: Bundle = .main) throws {
        guard let url = bundle.url(forResource: "labels", withExtension: "bin") else { throw Failure.missing }
        try self.init(data: Data(contentsOf: url, options: .alwaysMapped))
    }

    init(data: Data) throws {
        guard data.count >= 4 else { throw Failure.damaged }
        self.data = data
        count = data.withUnsafeBytes { Int(UInt32(littleEndian: $0.loadUnaligned(as: UInt32.self))) }
    }

    /// Calls `body` for each entry in order. Return false to stop.
    func forEach(_ body: (Int64, String) -> Bool) throws {
        try data.withUnsafeBytes { raw in
            var p = 4
            for _ in 0..<count {
                guard p + 9 <= raw.count else { throw Failure.damaged }
                let number = Int64(UInt64(littleEndian: raw.loadUnaligned(fromByteOffset: p, as: UInt64.self)))
                let length = Int(raw[p + 8])
                p += 9
                guard p + length <= raw.count else { throw Failure.damaged }
                let go = autoreleasepool {
                    body(number, String(decoding: UnsafeRawBufferPointer(rebasing: raw[p..<(p + length)]), as: UTF8.self))
                }
                p += length
                if !go { return }
            }
        }
    }

    func name(for number: Int64) -> String? {
        var found: String?
        try? forEach { n, name in
            if n == number { found = name }
            return n < number
        }
        return found
    }

    /// "(604) 555-0100" and "+1 604 555 0100" both become 16045550100.
    static func normalize(_ text: String) -> Int64? {
        let firstLine = text.split(whereSeparator: \.isNewline).first.map(String.init) ?? text
        let digits = firstLine.filter { $0.isASCII && $0.isNumber }
        if digits.count == 10 { return Int64("1" + digits) }
        if digits.count == 11, digits.hasPrefix("1") { return Int64(digits) }
        return nil
    }
}
