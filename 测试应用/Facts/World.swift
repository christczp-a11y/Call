import Foundation

/// Numbers from outside North America: line type, place, phone company, whether such a number can exist, and the time there.
/// All of it comes from Google's public numbering metadata (libphonenumber, Apache 2.0), packed by exportworld.py.
/// There are no complaint data for these numbers, so the card says so instead of guessing.
struct World {
    private struct Plan: Decodable {
        struct Pattern: Decodable {
            let regex: String, lengths: [Int]
            init(from decoder: Decoder) throws { var c = try decoder.unkeyedContainer(); regex = try c.decode(String.self); lengths = try c.decode([Int].self) }
        }
        struct Kind: Decodable {
            let name: String, regex: String, lengths: [Int]
            init(from decoder: Decoder) throws { var c = try decoder.unkeyedContainer(); name = try c.decode(String.self); regex = try c.decode(String.self); lengths = try c.decode([Int].self) }
        }
        struct Place: Decodable { let zh: String, en: String, all: Pattern?, lead: String?, same: Bool, kinds: [Kind] }
        let places: [Place], geoMobile: Bool, nowhere: Bool, shared: [String]?
    }
    /// Sorted UInt64 per number prefix: ("1" + digits) << 20 | line in the text file.
    private struct Prefixes {
        let index: Data, lines: [Substring]
        init(_ folder: URL, _ name: String) throws {
            index = try Data(contentsOf: folder.appendingPathComponent(name + ".bin"), options: .alwaysMapped)
            lines = String(decoding: try Data(contentsOf: folder.appendingPathComponent(name + ".txt")), as: UTF8.self).split(separator: "\n", omittingEmptySubsequences: false)
        }
        /// The entry with the longest prefix that fits.
        func find(_ digits: String) -> [String]? {
            for k in stride(from: min(digits.count, 12), to: 0, by: -1) {
                let key = UInt64("1" + digits.prefix(k))!
                let row: Int? = index.withUnsafeBytes { raw in
                    func at(_ i: Int) -> UInt64 { UInt64(littleEndian: raw.loadUnaligned(fromByteOffset: i * 8, as: UInt64.self)) }
                    var lo = 0, hi = raw.count / 8
                    while lo < hi { let mid = (lo + hi) / 2; if at(mid) >> 20 < key { lo = mid + 1 } else { hi = mid } }
                    return lo < raw.count / 8 && at(lo) >> 20 == key ? Int(at(lo) & 0xFFFFF) : nil
                }
                if let row { return lines[row].split(separator: "\t", omittingEmptySubsequences: false).map(String.init) }
            }
            return nil
        }
    }

    private let plans: [String: Plan], areas: Prefixes, companies: Prefixes, zones: Prefixes

    init(folder: URL) throws {
        plans = try JSONDecoder().decode([String: Plan].self, from: Data(contentsOf: folder.appendingPathComponent("world.json")))
        areas = try Prefixes(folder, "places"); companies = try Prefixes(folder, "carriers"); zones = try Prefixes(folder, "zones")
    }

    // MARK: The numbering plan

    private static func fits(_ digits: String, _ regex: String, whole: Bool = true) -> Bool {
        digits.range(of: whole ? "^(?:\(regex))$" : "^(?:\(regex))", options: .regularExpression) != nil
    }
    private static func kind(_ n: String, _ p: Plan.Place) -> String? {
        guard let all = p.all, all.lengths.isEmpty || all.lengths.contains(n.count), fits(n, all.regex) else { return nil }
        func isKind(_ name: String) -> Bool { p.kinds.contains { $0.name == name && ($0.lengths.isEmpty || $0.lengths.contains(n.count)) && fits(n, $0.regex) } }
        for name in ["premium", "free", "shared", "voip", "personal", "pager", "company", "voicemail"] where isKind(name) { return name }
        if isKind("fixed") { return p.same || isKind("mobile") ? "either" : "fixed" }
        return !p.same && isKind("mobile") ? "mobile" : nil
    }
    private func place(_ n: String, _ plan: Plan) -> (Plan.Place, String)? {
        guard plan.places.count > 1 else { return Self.kind(n, plan.places[0]).map { (plan.places[0], $0) } }
        for p in plan.places {
            if let lead = p.lead { if Self.fits(n, lead, whole: false) { return Self.kind(n, p).map { (p, $0) } } }
            else if let k = Self.kind(n, p) { return (p, k) }
        }
        return nil
    }

    private static let words = ["mobile": ("手机", "Mobile"), "fixed": ("固话", "Landline"), "either": ("固话或手机", "Landline or mobile"), "voip": ("网络电话", "Internet phone"), "free": ("免费电话", "Toll-free line"), "premium": ("收费电话", "Premium-rate line"),
                                "shared": ("分摊付费电话", "Shared-cost line"), "personal": ("个人转接号", "Personal number"), "pager": ("寻呼机", "Pager"), "company": ("企业统一号码", "Company number"), "voicemail": ("语音信箱", "Voicemail")]

    // MARK: The words

    struct Finding { let headline: String, note: String, foot: String, rows: [(String, String)] }

    /// `text` starts with "+" and is not +1.
    func look(_ text: String, now: Date, english: Bool) -> Finding {
        func say(_ zh: String, _ en: String) -> String { english ? en : zh }
        let d = text.filter { $0.isASCII && $0.isNumber }, foot = say("国外号码没有投诉数据，不猜", "No complaint data abroad, so no guess")
        guard let code = [1, 2, 3].map({ String(d.prefix($0)) }).first(where: { plans[$0] != nil }), let plan = plans[code] else {
            return Finding(headline: say("没有这个国家代码", "No such country code"), note: say("国际上没分配过，多半是伪造的", "Never handed out; likely faked"), foot: "", rows: [])
        }
        var n = String(d.dropFirst(code.count)), found = place(n, plan)
        if found == nil, n.hasPrefix("0"), !n.hasPrefix("00"), let again = place(String(n.dropFirst()), plan) { n = String(n.dropFirst()); found = again }      // the domestic 0 left in front by mistake
        let first = plan.places[0], main = (first.zh, first.en)

        guard let (p, kind) = found else {
            let home = plan.shared.map { ($0[0], $0[1]) } ?? main, lengths = first.all?.lengths ?? [], good = lengths.contains(n.count), few = lengths.first ?? 0, many = lengths.last ?? 0
            let zhWant = lengths.count == 1 ? "应为 \(few) 位" : "应为 \(few) 到 \(many) 位", enWant = lengths.count == 1 ? "should be \(few)" : "should be \(few) to \(many)"
            var rows = [(say("国家代码 ", "Country code ") + "+" + code, say(home.0, home.1)), (say("位数", "Digits"), say("+\(code) 后面 \(n.count) 位，" + (good ? "对得上" : zhWant), "\(n.count) after +\(code); " + (good ? "fits" : enWant)))]
            if good { rows.append((say("号段", "Number block"), say("公开的编号规则里没有", "Not in the public numbering plan"))) }
            return Finding(headline: plan.nowhere ? say("没有这种号码", "No such number") : say(home.0 + "没有这种号码", "No such number in " + home.1), note: say("对不上编号规则，可能是伪造的", "Does not fit the numbering plan; may be faked"), foot: foot, rows: rows)
        }
        if plan.nowhere { return Finding(headline: say(p.zh, p.en), note: say("不属于任何国家", "Belongs to no country"), foot: foot, rows: [(say("国家代码 ", "Country code ") + "+" + code, say(p.zh, p.en))]) }

        let word = Self.words[kind]!, geographic = kind == "fixed" || kind == "either" || (kind == "mobile" && plan.geoMobile), whole = code + n, column = english ? 1 : 0
        let company = ["mobile", "either", "pager"].contains(kind) ? companies.find(whole)?[column] ?? "" : "", area = geographic ? areas.find(whole)?[column] ?? "" : ""
        var rows = [(say("号段", "Number block"), say(word.0, word.1) + (company.isEmpty ? "" : say("，", ", ") + company))]
        if !area.isEmpty, area != p.zh, area != p.en { rows.append((say("归属地", "From"), area)) }
        rows.append((say("号码规则", "Numbering plan"), say("位数和号段都对得上", "Length and block both fit")))
        if code == "222" { rows.append((say("美国 FCC 警告", "FCC warning"), say("常见响一声骗回拨", "One-ring call-back trick"))) }
        let names = (geographic ? zones.find(whole) : zones.find(code))?[0].split(separator: "&").map(String.init) ?? [], there = names.compactMap(TimeZone.init(identifier:))
        if let zone = there.first, Set(there.map { $0.secondsFromGMT(for: now) }).count == 1 { rows.append((say("那边现在", "Local time there"), Self.clock(now, zone, english))) }
        let either = kind == "either"
        return Finding(headline: say(p.zh + "的" + (either ? "号码" : word.0), (either ? "Number" : word.1) + ", " + p.en), note: kind == "premium" ? say("回拨会另外收费", "Calling back costs extra") : say("回拨按国际长途收费", "Calling back costs international rates"), foot: foot, rows: rows)
    }

    static func clock(_ now: Date, _ zone: TimeZone, _ english: Bool) -> String {
        var c = Calendar(identifier: .gregorian); c.timeZone = zone
        let q = c.dateComponents([.weekday, .hour, .minute], from: now), h = q.hour!, twelve = "\(h % 12 == 0 ? 12 : h % 12):" + String(format: "%02d", q.minute!)
        if english { return ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"][q.weekday! - 1] + " " + twelve + (h < 12 ? " AM" : " PM") }
        let part = h < 6 ? "凌晨" : h < 9 ? "早上" : h < 12 ? "上午" : h < 13 ? "中午" : h < 18 ? "下午" : "晚上"
        return "周" + ["日", "一", "二", "三", "四", "五", "六"][q.weekday! - 1] + part + " " + twelve
    }
}
