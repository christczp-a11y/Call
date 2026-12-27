import Foundation

/// Every complaint about an unwanted call that the US regulator (FCC) published in the past 13 months, kept on the phone and extended there once a day.
/// File: "CPL1", UInt32 count, Double newest publication time (seconds since 1970), then sorted UInt64 = number << 20 | day since 2020-01-01 << 6 | heard.
struct Complaints {
    /// What the person heard: 1 a live person, 2 a recording, 0 not noted.
    static let live: UInt64 = 1, recording: UInt64 = 2
    private let data: Data
    let count: Int, published: Date

    init(data: Data) throws {
        guard data.count >= 16, data.prefix(4).elementsEqual("CPL1".utf8) else { throw CocoaError(.fileReadCorruptFile) }
        count = data.withUnsafeBytes { Int(UInt32(littleEndian: $0.loadUnaligned(fromByteOffset: 4, as: UInt32.self))) }
        published = Date(timeIntervalSince1970: data.withUnsafeBytes { Double(bitPattern: UInt64(littleEndian: $0.loadUnaligned(fromByteOffset: 8, as: UInt64.self))) })
        guard data.count == 16 + count * 8 else { throw CocoaError(.fileReadCorruptFile) }
        self.data = data
    }

    /// The days that count: everything before this day. With old data the window stops where the data stop, so silence is never mistaken for "no complaints".
    func today(_ now: Date = Date()) -> Int { min(Self.day(now), Self.day(published) + 1) }

    /// Local calendar day, counted from 2020-01-01.
    static func day(_ date: Date, _ zone: TimeZone = .current) -> Int { Int(((date.timeIntervalSince1970 + Double(zone.secondsFromGMT(for: date))) / 86400).rounded(.down)) - 18262 }

    /// All complaints whose number starts with `prefix`.
    private func each(_ prefix: String, _ body: (UInt64) -> Void) {
        let span = (0..<(10 - prefix.count)).reduce(UInt64(1)) { a, _ in a * 10 }, from = UInt64(prefix)! * span
        data.withUnsafeBytes { raw in
            func at(_ i: Int) -> UInt64 { UInt64(littleEndian: raw.loadUnaligned(fromByteOffset: 16 + i * 8, as: UInt64.self)) }
            var lo = 0, hi = count
            while lo < hi { let mid = (lo + hi) / 2; if at(mid) >> 20 < from { lo = mid + 1 } else { hi = mid } }
            while lo < count, at(lo) >> 20 < from + span { body(at(lo)); lo += 1 }
        }
    }

    /// Different numbers complained about in the 30 and in the 365 days before `today`; and, for half a year, how many heard a recording out of all who said what they heard.
    func numbers(_ prefix: String, _ today: Int) -> (month: Int, year: Int, recordings: Int, heard: Int) {
        var month = 0, year = 0, recordings = 0, heard = 0, lastMonth: UInt64 = 0, lastYear: UInt64 = 0
        each(prefix) { x in
            let n = x >> 20, ago = today - Int(x >> 6 & 0x3FFF), h = x & 3
            guard ago > 0, ago <= 365 else { return }
            if n != lastYear { year += 1; lastYear = n }
            if ago <= 30, n != lastMonth { month += 1; lastMonth = n }
            if ago <= 180, h > 0 { heard += 1; if h == Self.recording { recordings += 1 } }
        }
        return (month, year, recordings, heard)
    }

    /// Days on which this very number was complained about.
    func reports(_ number: String, _ today: Int) -> (month: Int, year: Int) {
        var month = 0, year = 0
        each(number) { let ago = today - Int($0 >> 6 & 0x3FFF); if ago > 0, ago <= 365 { year += 1; if ago <= 30 { month += 1 } } }
        return (month, year)
    }

    // MARK: Daily update

    /// One row of the regulator's open interface. The request names a date and nothing else: no number ever leaves the phone.
    private struct Row: Decodable {
        let created: String, issued: String?, number: String?, heard: String?
        enum CodingKeys: String, CodingKey { case created = ":created_at", issued = "issue_date", number = "caller_id_number", heard = "type_of_call_or_messge" }
    }
    static let page = 5000

    /// Rows published after the newest one we hold, oldest first. Everything published in one batch carries the same moment, so pages are counted by offset, never by time.
    /// `recent` leaves out calls older than 45 days; it keeps the download small should the regulator ever publish its whole table anew.
    func page(_ number: Int, recent: Bool = false) -> URL {
        var filter = ":created_at > '\(Self.stamp(published))'"
        if recent { filter += " AND issue_date >= '\(Self.stamp(published.addingTimeInterval(-45 * 86400)).prefix(10))T00:00:00'" }
        var u = URLComponents(string: "https://opendata.fcc.gov/resource/vakf-fz8e.json")!
        u.queryItems = [URLQueryItem(name: "$select", value: ":created_at,issue_date,caller_id_number,type_of_call_or_messge"), URLQueryItem(name: "$where", value: filter),
                        URLQueryItem(name: "$order", value: ":created_at,:id"), URLQueryItem(name: "$limit", value: "\(Self.page)"), URLQueryItem(name: "$offset", value: "\(number * Self.page)")]
        return u.url!
    }

    static func rows(_ json: Data) throws -> Int { try JSONDecoder().decode([Row].self, from: json).count }

    /// This list plus the downloaded pages, as a new file. Complaints older than 400 days are dropped.
    func adding(_ pages: [Data]) throws -> (file: Data, new: Int) {
        let rows = try pages.flatMap { try JSONDecoder().decode([Row].self, from: $0) }; var newest = published, best: [UInt64: UInt64] = [:]
        var all = data.withUnsafeBytes { raw in (0..<count).map { UInt64(littleEndian: raw.loadUnaligned(fromByteOffset: 16 + $0 * 8, as: UInt64.self)) } }
        for x in all { best[x >> 6] = x & 63 }
        let before = best.count
        for r in rows {
            if let t = Self.time(r.created), t > newest { newest = t }
            guard let d = r.issued.flatMap({ Self.time(String($0.prefix(10)) + "T00:00:00.000Z") }), let n = r.number?.filter({ $0.isASCII && $0.isNumber }), n.count == 10, n.utf8.first! > 49, Array(n.utf8)[3] > 49 else { continue }
            let day = Self.day(d, TimeZone(secondsFromGMT: 0)!); guard day > 0, day < 0x3FFF else { continue }
            let what = r.heard?.lowercased() ?? "", h = what.contains("prerecorded") ? Self.recording : what.contains("live") ? Self.live : 0, key = UInt64(n)! << 14 | UInt64(day)
            best[key] = max(best[key] ?? 0, h)
        }
        let oldest = Self.day(newest) - 400
        all = best.filter { Int($0.key & 0x3FFF) >= oldest }.map { $0.key << 6 | $0.value }.sorted()
        var out = Data("CPL1".utf8)
        withUnsafeBytes(of: UInt32(all.count).littleEndian) { out.append(contentsOf: $0) }
        withUnsafeBytes(of: newest.timeIntervalSince1970.bitPattern.littleEndian) { out.append(contentsOf: $0) }
        all.withUnsafeBufferPointer { out.append(contentsOf: UnsafeRawBufferPointer($0)) }
        return (out, best.count - before)
    }

    private static let format: DateFormatter = { let f = DateFormatter(); f.locale = Locale(identifier: "en_US_POSIX"); f.timeZone = TimeZone(secondsFromGMT: 0); f.dateFormat = "yyyy-MM-dd'T'HH:mm:ss.SSS'Z'"; return f }()
    static func stamp(_ d: Date) -> String { format.string(from: d) }
    static func time(_ s: String) -> Date? { format.date(from: s) }
}
