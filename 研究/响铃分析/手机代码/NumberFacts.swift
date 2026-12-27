import Foundation

/// What one ringing number is made of, worked out from tables that sit on the phone. Nothing is sent anywhere.
///
/// blocks.bin  one UInt16 per 1,000 numbers in North America: 0 = not in use, else a row of combos.bin
/// combos.bin  line type, province or state, holder, city
/// shops.bin   one UInt8 per 1,000 numbers: how many are listed on the map as a business
/// heat.bin    1,000-blocks complained about in the past year: 30 days, 365 days, recordings, voice calls
/// own.bin     single numbers complained about in the past year: 30 days, 365 days
/// countries.txt  calling codes outside North America
struct NumberFacts {
    enum Region: String { case ca = "CA", us = "US", tollFree = "TF" }
    struct Part: Equatable { let name: String; let tenths: Int }
    struct Row: Equatable { let label: String; let value: String; let times: String }
    struct Card {
        let headline: String, note: String, number: String
        let parts: [Part], rows: [Row]
        let spam: Double, shop: Double, person: Double
        /// False when the ten squares would say nothing useful: nobody holds the number, it is abroad, or an organisation has published it.
        let showsParts: Bool
    }
    struct Official { let headline: String, note: String, rows: [(String, String)] }

    private struct Model: Decodable {
        struct Segment: Decodable { let b: [String: Double]; let w: [String: [String: [String: Double]]]; let times: [String: [String: Double]] }
        let asof: String; let seg: [String: Segment]; let rec: [String: Double]
    }
    private struct Holder { let line: String, brand: String, groupCA: String, groupUS: String, recordingCA: Double, recordingUS: Double }
    private struct Block { let type: String, area: String, holder: Holder, city: String }

    private let blocks: Data, combos: Data, shops: Data, heat: Data, own: Data
    private let holders: [Substring], cities: [Substring]
    private let areas: [String: (country: String, place: String)], prefixes: Set<Substring>, countries: [String: (String, String)]
    private let model: Model
    let english: Bool
    var asOf: String { model.asof }

    init(folder: URL, english: Bool = false) throws {
        func data(_ name: String) throws -> Data { try Data(contentsOf: folder.appendingPathComponent(name), options: .alwaysMapped) }
        func lines(_ name: String) throws -> [Substring] { String(decoding: try data(name), as: UTF8.self).split(separator: "\n", omittingEmptySubsequences: false) }
        blocks = try data("blocks.bin"); combos = try data("combos.bin"); shops = try data("shops.bin"); heat = try data("heat.bin"); own = try data("own.bin")
        holders = try lines("holders.txt"); cities = try lines("cities.txt"); prefixes = Set(try lines("prefixes.txt"))
        var a: [String: (country: String, place: String)] = [:]
        for l in try lines("areas.txt") where !l.isEmpty { let f = l.split(separator: "\t", omittingEmptySubsequences: false); a[String(f[0])] = (String(f[1]), String(f[2])) }
        areas = a
        var w: [String: (String, String)] = [:]
        for l in try lines("countries.txt") where !l.isEmpty { let f = l.split(separator: "\t"); w[String(f[0])] = (String(f[1]), String(f[2])) }
        countries = w
        model = try JSONDecoder().decode(Model.self, from: try data("model.json"))
        self.english = english
    }

    // MARK: Look-ups

    private static func slot(_ n: [Int]) -> Int? {
        guard n[0] > 1, n[3] > 1 else { return nil }
        return ((n[0] - 2) * 100 + n[1] * 10 + n[2]) * 8000 + (n[3] - 2) * 1000 + n[4] * 100 + n[5] * 10 + n[6]
    }

    private func block(_ slot: Int?) -> Block? {
        guard let slot else { return nil }
        let row = blocks.withUnsafeBytes { Int(UInt16(littleEndian: $0.loadUnaligned(fromByteOffset: slot * 2, as: UInt16.self))) }
        guard row > 0 else { return nil }
        return combos.withUnsafeBytes { raw in
            let p = (row - 1) * 8
            let area = String(decoding: UnsafeRawBufferPointer(rebasing: raw[(p + 1)..<(p + 3)]), as: UTF8.self).trimmingCharacters(in: .whitespaces)
            let h = Int(UInt16(littleEndian: raw.loadUnaligned(fromByteOffset: p + 3, as: UInt16.self))), c = Int(UInt16(littleEndian: raw.loadUnaligned(fromByteOffset: p + 5, as: UInt16.self)))
            let f = holders[h].split(separator: "\t", omittingEmptySubsequences: false).map(String.init)
            return Block(type: String(UnicodeScalar(raw[p])), area: area, holder: Holder(line: f[0], brand: f[1], groupCA: f[2], groupUS: f[3], recordingCA: Double(f[4])!, recordingUS: Double(f[5])!), city: String(cities[c]))
        }
    }

    /// Binary search for `key` among fixed-size records whose first bytes are the sorted key.
    private static func find<K: FixedWidthInteger>(_ key: K, in data: Data, size: Int) -> [Int]? {
        data.withUnsafeBytes { raw in
            var lo = 0, hi = raw.count / size
            while lo < hi { let mid = (lo + hi) / 2; if K(littleEndian: raw.loadUnaligned(fromByteOffset: mid * size, as: K.self)) < key { lo = mid + 1 } else { hi = mid } }
            guard lo * size < raw.count, K(littleEndian: raw.loadUnaligned(fromByteOffset: lo * size, as: K.self)) == key else { return nil }
            return stride(from: lo * size + MemoryLayout<K>.size, to: (lo + 1) * size, by: 2).map { Int(UInt16(littleEndian: raw.loadUnaligned(fromByteOffset: $0, as: UInt16.self))) }
        }
    }

    // MARK: The card

    /// `digits`: ten digits. `listed`: who the map or a government list says holds the number. `calls`/`today`: how often this number has rung this phone.
    func card(_ digits: String, listed: NameList.Entry? = nil, official: Official? = nil, calls: Int = 1, today: Int = 1) -> Card? {
        let d = digits.utf8.map { Int($0) - 48 }
        guard d.count == 10, d.allSatisfy({ (0...9).contains($0) }) else { return nil }
        func say(_ zh: String, _ en: String) -> String { english ? en : zh }
        let area = String(digits.prefix(3)), prefix = digits.prefix(6), tollFree = Self.tollFree.contains(area)
        let shown = (tollFree ? "1 " : "") + "(\(area)) \(digits.dropFirst(3).prefix(3))-\(digits.suffix(4))"
        let known = areas[area], region: Region = tollFree ? .tollFree : known?.country == "CANADA" ? .ca : .us

        if let far = Self.abroad[area] {        // looks North American, is not
            var rows = [Row(label: say("区号 ", "Area code ") + area, value: say(far.0, far.1), times: "")]
            if Self.oneRing.contains(area) { rows.append(Row(label: say("美国 FTC 警告", "FTC warning"), value: say("常见响一声骗回拨", "One-ring call-back trick"), times: "")) }
            if calls > 1 { rows.append(called(calls, today)) }
            return Card(headline: say(far.0 + "的号码", "From " + far.1), note: say("回拨按国际长途收费", "Calling back costs international rates"), number: shown, parts: [], rows: rows, spam: 0, shop: 0, person: 0, showsParts: false)
        }

        if let known, known.place.isEmpty, !tollFree {
            return Card(headline: say("少见的区号", "Unusual area code"), note: say("不属于任何城市", "Not tied to any city"), number: shown, parts: [], rows: [Row(label: say("区号 ", "Area code ") + area, value: say("特殊服务，比如卫星电话", "Special services, such as satellite"), times: "")] + (calls > 1 ? [called(calls, today)] : []), spam: 0, shop: 0, person: 0, showsParts: false)
        }

        let slot = Self.slot(d), b = block(slot), key = UInt32(digits.prefix(7))!
        let mine = Self.find(UInt64(digits)!, in: own, size: 12) ?? [0, 0], near = Self.find(key, in: heat, size: 12) ?? [0, 0, 0, 0]
        let month = near[0] - (mine[0] > 0 ? 1 : 0), year = near[1] - (mine[1] > 0 ? 1 : 0)
        var wide = -near[0]
        for i in 0..<10 { wide += Self.find(key / 10 * 10 + UInt32(i), in: heat, size: 12)?[0] ?? 0 }
        var stores = slot.map { Int(shops[shops.startIndex + $0]) } ?? 0
        if listed != nil { stores = max(stores - 1, 0) }

        // 1. Which group each fact falls in, and what it is worth.
        let m = model.seg[region.rawValue]!, kind = tollFree ? area : b?.type ?? "none"
        let heatBin = Self.bin(month, [0, 1, 2, 4], ["0", "1", "2", "3-4", "5+"]), yearBin = Self.bin(year - month, [0, 1, 3, 9], ["0", "1", "2-3", "4-9", "10+"]), shopBin = Self.bin(stores, [0, 4, 19, 59], ["0", "1-4", "5-19", "20-59", "60+"])
        let facts = [("heat", heatBin), ("year", yearBin), ("wide", Self.bin(wide, [0, 1, 2, 4, 9], ["0", "1", "2", "3-4", "5-9", "10+"])), ("shops", shopBin), ("neat", String(Self.neat(d))), ("kind", kind),
                     ("holder", region == .ca ? b?.holder.groupCA ?? "~1" : region == .us ? b?.holder.groupUS ?? "~1" : "~1")]
        func score(_ group: String) -> Double? {
            guard let start = m.b[group], let w = m.w[group] else { return nil }
            var s = 0.0
            for (name, value) in facts { s += w[name]?[value] ?? 0 }
            s += start
            if mine[1] > 0 { s += mine[1] == 1 ? 4.0 : 5.3 }
            if listed != nil { s += group == "biz" ? -3.4 : 1.6 }
            return s
        }

        // 2. Three shares that add up to one.
        let prior = tollFree ? (0.40, 0.60, 0.0) : (0.25, 0.35, 0.40)
        let shopPart = prior.1 * exp(-(score("biz") ?? 0)), personPart = tollFree ? 0 : prior.2 * exp(-(score("ppl") ?? 0)), all = prior.0 + shopPart + personPart
        let p = [prior.0 / all, shopPart / all, personPart / all], top = p[1] > p[0] ? (p[2] > p[1] ? 2 : 1) : (p[2] > p[0] ? 2 : 0), t = Self.tenths(p)

        // 3. Words.
        let missing = known == nil || (region == .ca && b == nil && !prefixes.contains(prefix))
        let headline: String, note: String
        if let official { headline = official.headline; note = official.note }
        else if missing { headline = say("这个号段没人在用", "Nobody has this number"); note = say("没分给任何电话公司，多半是伪造的", "Not given to any phone company; likely faked") }
        else if mine[0] >= 3 { headline = say("这个号码 30 天被投诉 \(mine[0]) 次", "\(mine[0]) complaints in 30 days"); note = "" }
        else if let listed {
            headline = listed.name
            switch listed.source {
            case .map: note = say("地图资料这样登记", "As listed on the map")
            case .mapCopied: note = say("骗子常冒用这类号码", "Scammers often copy numbers like this")
            case .register: note = say("政府名单这样登记", "As listed in a public register")
            case .directory: note = say("政府电话簿这样登记，骗子常冒用", "Government line, often faked by scammers")
            }
        }
        else if top == 0, p[0] >= 0.5 { headline = t[0] < 7 ? say("可能是骚扰推销", "Could be telemarketing") : say(Self.share(p[0], t[0]) + "像骚扰推销", "Likely telemarketing"); note = "" }
        else if t[top] < 5 || top == 0 || (tollFree && t[top] == 5) { headline = tollFree ? say("推销或客服，各一半", "Telemarketing or support") : say("三种都有可能", "Could be any of these"); note = "" }
        else { headline = say(Self.share(p[top], t[top]) + "像" + (tollFree ? "公司客服" : top == 1 ? "店家或公司" : "私人电话"), top == 1 ? "Likely a business" : "Likely a person"); note = "" }

        var place = ""
        if region == .ca, let b, !b.area.isEmpty { place = say((Self.provinces[b.area] ?? b.area) + " " + b.city, "\(b.city), \(b.area)") }
        else if region == .us, known != nil { let s = b.map(\.area).flatMap { $0.isEmpty ? nil : $0 } ?? known!.place; place = say("美国" + (Self.states[s] ?? ""), s + ", USA") }

        var rows: [Row] = []
        if let official { rows = official.rows.map { Row(label: $0.0, value: $0.1, times: "") } }
        else if missing {
            rows = [Row(label: say("区号 ", "Area code ") + area, value: known == nil ? say("没有这个区号", "No such area code") : say(Self.provinces[known!.place]!, known!.place), times: "")]
            if known != nil { rows.append(Row(label: say("号段 ", "Prefix ") + "\(area)-\(digits.dropFirst(3).prefix(3))", value: say("没分给电话公司", "Not given out"), times: times(14))) }
        } else {
            let line = tollFree ? say("免费电话 ", "Toll-free ") + area : b.map { say($0.holder.line + "，", (Self.lines[$0.holder.line] ?? "") + ", ") + $0.holder.brand } ?? say("没分给电话公司", "Not assigned")
            let kindTimes = m.times["kind"]?[kind], both = m.times["kind|shops"]?[kind + "|" + shopBin], hot = month > 0 || year > 0
            let nearRow = Row(label: say("同号段投诉", "Complaints next door"), value: month > 0 ? say("30 天 \(month) 个", "\(month) in 30 days") : year > 0 ? say("一年 \(year) 个", "\(year) this year") : say("一年内没有", "None this year"),
                              times: times(month > 0 ? m.times["heat"]?[heatBin] : year > 0 ? m.times["year"]?[yearBin] : m.times["heat"]?["0"]))
            if mine[1] > 0, mine[0] < 3 { rows.append(Row(label: say("这个号码被投诉", "Complaints, this number"), value: say("一年 \(mine[1]) 次", "\(mine[1]) this year"), times: times(mine[1] == 1 ? 55 : 200))) }
            if hot { rows.append(nearRow) }
            rows.append(Row(label: say("号段", "Number block"), value: line, times: times(kindTimes)))
            rows.append(Row(label: say("同号段店家", "Businesses next door"), value: stores == 0 ? say("没有", "None") : region == .ca ? say("\(stores) 家", "\(stores)") : say("约 \(stores) 家", "about \(stores)"),
                            times: times(both != nil && kindTimes != nil ? both! / kindTimes! : nil)))
            if !hot, mine[1] == 0 { rows.append(nearRow) }
            if top == 0, t[0] >= 7 {        // what complainers heard; says nothing when spam is only a maybe
                let r = recording(near, region, b), pct = Self.percent(r >= 0.5 ? r : 1 - r)
                rows.append(Row(label: say("接起来多半是", "If you pick up"), value: r >= 0.5 ? say("录音（\(pct)）", "a recording (\(pct))") : say("真人推销（\(pct)）", "a live seller (\(pct))"), times: ""))
            }
            if listed?.source.copied == true { rows = [nearRow, Row(label: say("号段", "Number block"), value: line, times: times(kindTimes))] }
            if !place.isEmpty { rows.append(Row(label: say("归属地", "From"), value: place, times: "")) }
        }
        if calls > 1 { rows = Array(rows.prefix(4)) + [called(calls, today)] }
        let names = tollFree ? [say("骚扰推销", "Telemarketing"), say("公司客服", "Support")] : [say("骚扰推销", "Telemarketing"), say("店家公司", "Business"), say("个人", "Person")]
        return Card(headline: headline, note: note, number: shown, parts: zip(names, t).map { Part(name: $0, tenths: $1) }, rows: rows, spam: p[0], shop: p[1], person: p[2], showsParts: official == nil && !missing && listed?.source.copied != true)
    }

    // MARK: Everything that is not a North American number

    /// The ten digits of a North American number, however the phone writes it; nil for anything else.
    static func digits(_ text: String) -> String? {
        let d = text.filter { $0.isASCII && $0.isNumber }
        if text.contains("+"), !d.hasPrefix("1") { return nil }
        return d.count == 10 ? d : d.count == 11 && d.hasPrefix("1") ? String(d.dropFirst()) : nil
    }

    /// What phones print in place of a number. The wording on iOS 27 still has to be seen on a real phone.
    private static let hidden: Set<String> = ["no caller id", "unknown", "unknown caller", "unknown number", "blocked", "private", "private number", "private caller", "restricted", "anonymous", "unavailable", "withheld", "无主叫号码", "未知", "未知来电"]

    /// A caller from abroad, a hidden one, or a number of the wrong length: every ring gets a card. Nil means a name, so somebody in the contacts.
    func other(_ raw: String, calls: Int = 1, today: Int = 1) -> Card? {
        func say(_ zh: String, _ en: String) -> String { english ? en : zh }
        func plain(_ headline: String, _ note: String, _ number: String, _ rows: [Row]) -> Card {
            Card(headline: headline, note: note, number: number, parts: [], rows: rows + (calls > 1 ? [called(calls, today)] : []), spam: 0, shop: 0, person: 0, showsParts: false)
        }
        let text = raw.trimmingCharacters(in: .whitespacesAndNewlines), d = text.filter { $0.isASCII && $0.isNumber }
        if Self.hidden.contains(text.lowercased()) {
            return plain(say("对方藏了号码", "Hidden number"), say("没有号码，算不出成分", "No number to work with"), "", [Row(label: say("会这样打的", "Who calls this way"), value: say("部分医院和警察局", "Some hospitals and police"), times: "")])
        }
        guard !d.isEmpty, text.allSatisfy({ ($0.isASCII && $0.isNumber) || $0.isWhitespace || "+()-.*#".contains($0) }) else { return nil }
        guard text.hasPrefix("+"), !d.hasPrefix("1") else {
            return plain(say("位数不对的号码", "Wrong number of digits"), say("北美的电话是 10 位", "North American numbers have 10"), text, [Row(label: say("这个号码", "This number"), value: say("\(d.count) 位", "\(d.count) digits"), times: "")])
        }
        for k in [3, 2, 1] {
            guard let c = countries[String(d.prefix(k))] else { continue }
            return plain(say(c.0 + "的号码", "From " + c.1), say("回拨按国际长途收费", "Calling back costs international rates"), text,
                         [Row(label: say("国家代码 ", "Country code ") + "+" + d.prefix(k), value: say(c.0, c.1), times: ""), Row(label: say("成分", "Make-up"), value: say("只算得出北美的号码", "North American numbers only"), times: "")])
        }
        return plain(say("没有这个国家", "No such country"), say("国家代码不存在，多半是伪造的", "The country code does not exist; likely faked"), text, [])
    }

    private func called(_ calls: Int, _ today: Int) -> Row {
        Row(label: english ? "Called you" : "打给你", value: today > 1 ? (english ? "\(today) times today" : "今天第 \(today) 次") : (english ? "\(calls) times" : "第 \(calls) 次"), times: "")
    }

    /// Of the complaints about calls like this one, the share that were a recording.
    private func recording(_ near: [Int], _ region: Region, _ b: Block?) -> Double {
        let base = region == .tollFree || b == nil ? (model.rec["\(region.rawValue)|none"] ?? 0.6) : region == .ca ? b!.holder.recordingCA : b!.holder.recordingUS
        return (Double(near[2]) + 4 * base) / (Double(near[3]) + 4)
    }

    private func times(_ x: Double?) -> String {
        guard let x else { return "" }
        if x >= 95 { return english ? "100×+" : "百倍以上" }
        if x >= 1.5 {
            let r = x >= 9.5 ? "\(Int((x / 10).rounded(.toNearestOrEven) * 10))" : x >= 1.75 ? "\(Int(x.rounded(.toNearestOrEven)))" : "1.5"
            return english ? r + "×" : r + " 倍"
        }
        return x >= 0.5 ? (english ? "Same" : "差不多") : (english ? "Rare" : "少见")
    }

    // MARK: Small rules

    private static func bin(_ v: Int, _ edges: [Int], _ names: [String]) -> String { for (e, n) in zip(edges, names) where v <= e { return n }; return names.last! }
    private static func neat(_ d: [Int]) -> Int {
        if d[7] == 0, d[8] == 0, d[9] == 0 { return 3 }
        if (d[8] == 0 && d[9] == 0) || Set(d[6...9]).count == 1 { return 2 }
        return Set(d[7...9]).count == 1 || d[9] == 0 ? 1 : 0
    }
    private static func percent(_ x: Double) -> String { String(format: "%.0f%%", x * 100) }
    private static func share(_ p: Double, _ tenths: Int) -> String { p >= 0.95 ? "九成以上" : ["零", "一", "二", "三", "四", "五", "六", "七", "八", "九"][tenths] + "成" }

    /// Ten squares. At 95% or more one square stays blank: a number alone can never prove anything.
    static func tenths(_ p: [Double]) -> [Int] {
        let q = p.map { $0 * 10 }; var b = q.map { Int($0) }
        for i in p.indices.sorted(by: { (Double(b[$0]) - q[$0], $0) < (Double(b[$1]) - q[$1], $1) }).prefix(max(0, 10 - b.reduce(0, +))) { b[i] += 1 }
        let i = p.indices.max(by: { (p[$0], -$0) < (p[$1], -$1) })!
        if p[i] >= 0.95 { return p.indices.map { $0 == i ? 9 : 0 } }
        if b[i] == 10 { b[i] = 9; b[p.indices.filter { $0 != i }.max(by: { (p[$0], -$0) < (p[$1], -$1) })!] = 1 }
        return b
    }

    private static let tollFree: Set<String> = ["800", "888", "877", "866", "855", "844", "833"]
    private static let oneRing: Set<String> = ["268", "284", "473", "664", "649", "767", "809", "829", "849", "876"]
    private static let lines = ["网络电话": "Internet phone", "手机": "Mobile", "固话": "Landline", "手机或固话": "Mobile or landline", "企业线路": "Business line", "固话或网络电话": "Landline or internet"]
    private static let provinces = ["BC": "卑诗省", "AB": "阿省", "SK": "萨省", "MB": "曼省", "ON": "安省", "QC": "魁省", "NB": "新不伦瑞克", "NS": "新斯科舍", "PE": "爱德华王子岛", "NL": "纽芬兰", "YT": "育空", "NT": "西北地区", "NU": "努纳武特"]
    private static let states = ["AL": "阿拉巴马", "AK": "阿拉斯加", "AZ": "亚利桑那", "AR": "阿肯色", "CA": "加州", "CO": "科罗拉多", "CT": "康涅狄格", "DE": "特拉华", "DC": "华盛顿特区", "FL": "佛罗里达", "GA": "乔治亚", "HI": "夏威夷", "ID": "爱达荷", "IL": "伊利诺伊", "IN": "印第安纳", "IA": "爱荷华", "KS": "堪萨斯", "KY": "肯塔基", "LA": "路易斯安那", "ME": "缅因", "MD": "马里兰", "MA": "麻省", "MI": "密歇根", "MN": "明尼苏达", "MS": "密西西比", "MO": "密苏里", "MT": "蒙大拿", "NE": "内布拉斯加", "NV": "内华达", "NH": "新罕布什尔", "NJ": "新泽西", "NM": "新墨西哥", "NY": "纽约州", "NC": "北卡", "ND": "北达科他", "OH": "俄亥俄", "OK": "俄克拉何马", "OR": "俄勒冈", "PA": "宾州", "PR": "波多黎各", "RI": "罗德岛", "SC": "南卡", "SD": "南达科他", "TN": "田纳西", "TX": "德州", "UT": "犹他", "VT": "佛蒙特", "VA": "弗吉尼亚", "WA": "华盛顿州", "WV": "西弗吉尼亚", "WI": "威斯康星", "WY": "怀俄明", "AS": "美属萨摩亚", "GU": "关岛", "VI": "美属维尔京群岛", "MP": "北马里亚纳"]
    private static let abroad: [String: (String, String)] = ["242": ("巴哈马", "Bahamas"), "246": ("巴巴多斯", "Barbados"), "264": ("安圭拉", "Anguilla"), "268": ("安提瓜", "Antigua"), "284": ("英属维尔京群岛", "British Virgin Islands"), "345": ("开曼群岛", "Cayman Islands"), "441": ("百慕大", "Bermuda"), "473": ("格林纳达", "Grenada"), "649": ("特克斯和凯科斯群岛", "Turks & Caicos"), "658": ("牙买加", "Jamaica"), "664": ("蒙特塞拉特", "Montserrat"), "721": ("圣马丁", "Sint Maarten"), "758": ("圣卢西亚", "St. Lucia"), "767": ("多米尼克", "Dominica"), "784": ("圣文森特", "St. Vincent"), "809": ("多米尼加", "Dominican Republic"), "829": ("多米尼加", "Dominican Republic"), "849": ("多米尼加", "Dominican Republic"), "868": ("特立尼达和多巴哥", "Trinidad & Tobago"), "869": ("圣基茨和尼维斯", "St. Kitts & Nevis"), "876": ("牙买加", "Jamaica")]
}
