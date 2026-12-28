import Foundation

/// What one ringing number is made of, worked out from tables that sit on the phone, and from what the web said about it if somebody asked. This file asks nobody.
///
/// blocks.bin  one UInt16 per 1,000 numbers in North America: 0 = not in use, else a row of combos.bin
/// combos.bin  line type, province or state, holder, city, age of the block (Canada only)
/// shops.bin   one UInt8 per 1,000 numbers: how many have an owner we know of (map; in Canada also public registers and the federal directory)
/// centres.tsv hundreds of numbers (first eight digits) where a call centre is known to be, and for whom it rings: made from the numbers organisations say on their own pages they ring people from
/// us.bin      which American numbers belong to a business: the open map, the chains' own store finders, the health register. Not whose they are: 15 million names would take 200 MB
/// med.bin     those of them that stand on the public register of American health providers
/// Complaints  every complaint of the past 13 months, extended on the phone once a day
/// World       numbers from outside North America
struct NumberFacts {
    enum Region: String { case ca = "CA", us = "US", tollFree = "TF" }
    /// Who the squares stand for. `unsure` takes the place of `spam` where the evidence is not strong enough to say so of a number that may well be honest.
    enum Kind: Int { case spam, centre, shop, person, fake, unsure }
    struct Part: Equatable { let name: String, tenths: Int, kind: Kind }
    struct Row: Equatable { let label: String; let value: String; let times: String }
    struct Card {
        var headline: String, note: String
        let number: String, parts: [Part]
        var rows: [Row]
        let spam: Double, centre: Double, shop: Double, person: Double
        /// False when the ten squares would say nothing useful: nobody holds the number, it is abroad, or an organisation has published it.
        let showsParts: Bool
        /// Why there are no shares, when that is because no data exist: the ten squares are then drawn empty, with this line under them.
        var blank = ""
        /// The headline is the name of the owner.
        var named = false
        /// The number is genuine and belongs to police, a bank or the like: criminals show exactly these.
        var copied = false
        /// The card calls the number spam or faked. Never true of a number whose owner we know.
        var accused = false
        /// The card warns without accusing: nobody knows the owner and much speaks against the number, or somebody has complained about it.
        var careful = false
        /// The headline is what the owner of this phone once said about the number.
        var marked = false
    }
    /// An honest number must not be called spam. The word takes a number that nobody is known to hold, and: three complaints about it in a month, or one in a year and 19 chances in 20 (`sure`), or, when only its neighbours were complained about, 49 in 50 (`alone`).
    /// With less the card says that nobody knows the owner, and the dark share is called unsure. What that costs: falsely.py.
    private static let sure = 0.95, alone = 0.98
    /// What an organisation (or the police) says about a number on its own page. official.tsv, made by official.py.
    struct Official {
        /// fake = named as a scammer's number, never = "we never call from it", copied = "scammers copy it", calls = "we call from it", line = printed as its contact number
        enum Kind: String { case fake, never, copied, calls, line }
        let kind: Kind, name: String, site: String, month: String
        /// What its calls are about, where the page says so: a letter of `about`.
        let topic: String
        static let about: [String: (zh: String, en: String)] = ["d": ("募捐", "donations"), "s": ("做调查", "a survey"), "c": ("催收欠款", "a debt"), "f": ("银行卡异常提醒", "a card-fraud alert"), "v": ("退伍军人体检", "a VA medical exam"), "m": ("向会员推销", "offers for members"), "n": ("学校通知", "school notices")]
    }

    /// What a look on the web brought while the phone rang.
    enum Online: Equatable {
        case web(WebTrace)
        /// Only Apple's map knows the owner. Its terms want the map shown next to the name.
        case map(String)
        /// No connection, too slow, or the service refused.
        case failed
        /// The answer is still on its way: only for a number typed into the app.
        case asking
    }
    /// How often a public page or map names the owner: of numbers that spam comes from, of businesses, of private people.
    /// Measured in December 2026 on 218 numbers: 3 % of spam, 70 % of businesses. Taken with care here: the businesses of that test were ones that publish their number, and a business can ring from a line that stands nowhere.
    private static let printed = (spam: 0.05, shop: 0.50, person: 0.02)

    /// Names that scammers like to borrow, and the sites that really belong to them; the organisations on our own list come on top. Anybody can put up a page that calls a number "Microsoft Support".
    /// "=": only when the name says nothing more, since many an honest firm is called Apple or Bell something. Otherwise the words have to stand together: "Air Canada Vacations" is one, "Arctic Air Heating Canada" is not.
    private static let borrowed: [(words: Set<String>, phrase: String, alone: Bool, sites: [String])] = """
        microsoft: microsoft.com; =amazon: amazon.ca amazon.com; =amazon prime: amazon.ca amazon.com; =apple: apple.com; =apple store: apple.com; paypal: paypal.com; geek squad: geeksquad.ca geeksquad.com bestbuy.ca bestbuy.com; best buy: bestbuy.ca bestbuy.com
        =norton: norton.com; norton antivirus: norton.com; norton lifelock: norton.com lifelock.com; mcafee: mcafee.com; netflix: netflix.com; =google: google.com google.ca; =facebook: meta.com; coinbase: coinbase.com; ebay: ebay.ca ebay.com
        =visa: visa.ca visa.com; mastercard: mastercard.ca mastercard.com mastercard.us; american express: americanexpress.com; interac: interac.ca; =publishers clearing house: pch.com; walmart: walmart.ca walmart.com; costco: costco.ca costco.com
        rbc: rbc.com rbcroyalbank.com rbcwealthmanagement.com rbcinsurance.com rbcdirectinvesting.com; =royal bank: rbc.com rbcroyalbank.com; td canada trust: td.com tdcanadatrust.com; =td: td.com; td bank: td.com tdbank.com; bmo: bmo.com; =bank of montreal: bmo.com; cibc: cibc.com; scotiabank: scotiabank.com; tangerine bank: tangerine.ca
        =canada revenue agency: canada.ca cra-arc.gc.ca; =cra: canada.ca cra-arc.gc.ca; =service canada: canada.ca servicecanada.gc.ca; =government of canada: canada.ca gc.ca; cbsa: cbsa-asfc.gc.ca canada.ca; ircc: canada.ca cic.gc.ca; rcmp: rcmp.ca grc.ca rcmp-grc.gc.ca
        =irs: irs.gov; internal revenue service: irs.gov; social security administration: ssa.gov socialsecurity.gov; =medicare: medicare.gov
        canada post: canadapost.ca canadapost-postescanada.ca postescanada.ca; =ups: ups.com; fedex: fedex.com; =dhl: dhl.com; dhl express: dhl.com; purolator: purolator.com; usps: usps.com
        =rogers: rogers.com; =bell: bell.ca; =bell canada: bell.ca; telus: telus.com; =fido: fido.ca; =shaw: shaw.ca; air canada: aircanada.com; westjet: westjet.com; expedia: expedia.ca expedia.com; =booking com: booking.com; airbnb: airbnb.ca airbnb.com
        """.split { $0 == ";" || $0 == "\n" }.map { part in
            let f = part.split(separator: ":"), name = f[0].trimmingCharacters(in: .whitespaces), plain = name.replacingOccurrences(of: "=", with: "")
            return (WebTrace.telling(plain), " " + plain + " ", name.hasPrefix("="), f[1].split(separator: " ").map(String.init))
        }
    private static let desk: Set<String> = ["technical", "tech", "desk", "helpdesk", "helpline", "official", "centre", "center", "billing", "refund", "refunds", "account", "accounts", "department", "security", "fraud", "assistance", "24", "hour", "live", "agent"]

    /// Nil for an ordinary name. For one that scammers like to borrow: whether the page that gives it belongs to the organisation itself.
    private func lent(_ name: String, _ page: WebTrace) -> Bool? {
        let host = page.host ?? "", all = WebTrace.telling(name), words = all.subtracting(Self.desk), spoken = " " + WebTrace.words(name).joined(separator: " ") + " "
        if host == "canada.ca", page.own { return true }
        func theirs(_ sites: [String]) -> Bool { sites.contains { host == $0 || host.hasSuffix("." + $0) } }
        let known = Self.borrowed.filter { $0.alone ? $0.words == words || $0.words == all : spoken.contains($0.phrase) }
        if !known.isEmpty { return known.contains { theirs($0.sites) } }
        let ours = officials.values.filter { $0.kind != .fake && WebTrace.telling($0.name) == all }
        if !ours.isEmpty { return ours.contains { theirs([WebTrace.site($0.site)]) } }
        return name.range(of: Self.posed, options: .regularExpression) == nil ? nil : page.own
    }
    /// Police, banks and governments in the words of maps and web pages: "US Social Security Office", "United States Postal Service". Not the ones that only sound like it: "FBI Pizza", "Social Security Lawyers".
    private static let posed = #"(?i)\b(rcmp|police|gendarmerie|consulate|consulat|embassy|ambassade|revenue agency|credit union|caisse|banque|(?<!food )(?<!blood )bank)\b|^(the )?((u\. ?s\.?|us|united states) (government|postal|social security|department of|(district |bankruptcy |tax )?court|marshals?|secret service|citizenship|customs and border|treasury|immigration and)\b|social security(?!.*\b(law\w*|attorneys?|advocates?|advis\w+|solutions|planners?|analysts?|consult\w*|compensation|disability(?!\W+(adjud|determ)))\b)|internal revenue|government of |department of (the )?(treasury|justice|homeland|veterans|national defen[cs]e)|homeland security$|federal bureau of investigation|canada border services)"#

    /// Unlisted Canadian numbers that ring: spam, call centre, office, person. 29 % of such calls are unwanted (Hiya, Q4 2024, Canada); six tenths of those come from made-up numbers, four tenths from real call centres (collectors, phone companies, half of the telemarketing in Truecaller's Canadian figures, 2019); and .03 for call centres nobody minds: banks, clinics, surveys (assumed).
    private static let unlisted = (spam: 0.17, centre: 0.15, shop: 0.30, person: 0.38)
    /// How often such a number sits in a hundred where a call centre is known to be: 37 of 200 call-centre numbers, organisations taken one at a time; 217 of 1.4 million listed ones, 1 complained one.
    private static let nextDoor = (spam: 0.0005, centre: 0.30, shop: 0.0010, person: 0.0002)
    /// An office among the Canadian numbers that no list of ours has: about .6 of what it is among all.
    private static let offBook = 0.5

    private struct Model: Decodable {
        struct Segment: Decodable { let b: [String: Double]; let w: [String: [String: [String: Double]]]; let times: [String: [String: Double]] }
        let asof: String; let seg: [String: Segment]; let rec: [String: Double]
        /// Call centres against spam, by how many owners are known among the same 1,000 numbers.
        let busy: [String: [String: Double]]
    }
    /// `centre`: how much more often call centres rent their line here than spam does.
    private struct Holder { let line: String, brand: String, groupCA: String, groupUS: String, recordingCA: Double, recordingUS: Double, centre: Double }
    private struct Block { let type: String, area: String, holder: Holder, city: String
        /// 0 = handed out before 2012, 1 = 2012 to 2019, 2 = later. An old block where nobody is known is odd; a new one is not.
        let opened: Int }

    /// The provinces whose clock the phone shows, where knowing them has proved useful: Vancouver time is B.C., Toronto time Ontario and most of Quebec. In Manitoba and Saskatchewan the exam showed no gain.
    static func home(_ clock: TimeZone = .current) -> Set<String>? { homes[String(clock.identifier.split(separator: "/").last ?? "")] }
    private static let homes: [String: Set<String>] = [
        "Vancouver": ["BC"], "Dawson_Creek": ["BC"], "Fort_Nelson": ["BC"], "Creston": ["BC"], "Edmonton": ["AB"], "Toronto": ["ON", "QC"], "Montreal": ["ON", "QC"], "Thunder_Bay": ["ON", "QC"], "Nipigon": ["ON", "QC"], "Atikokan": ["ON", "QC"], "Blanc-Sablon": ["ON", "QC"],
        "Halifax": ["NS", "PE"], "Glace_Bay": ["NS", "PE"], "Moncton": ["NB"], "St_Johns": ["NL"], "Goose_Bay": ["NL"],
    ]
    /// The share of calls that come from the own province. Businesses: assumed. People: 81 % in, 15 % out, the rest unknown (FCC, 2008). Complained calls: nobody counts them in Canada; one half is the belief that does the least harm whatever the truth is (near.py).
    private static let local = (spam: 0.50, shop: 0.70, person: 0.84)
    /// The share of numbers that stand on the open map of the United States: complained ones 1.4 %, offices of the health register 43 %, people (assumed) 2 % (onmap.py).
    private static let mapped = (spam: 0.0142, shop: 0.429, person: 0.02)

    private let blocks: Data, combos: Data, shops: Data, american: NumberSet, clinics: NumberSet, complaints: Complaints, today: Int, home: Set<String>?
    private let holders: [Substring], cities: [Substring]
    /// `opens`: the day on which an area code that is already announced starts to work; nil when it works today.
    private let areas: [String: (country: String, place: String, opens: Int?)], prefixes: Set<Substring>, officials: [String: Official], centres: [String: (zh: String, en: String)]
    private let model: Model
    /// The real day, and the day the tables were made. Four months later they no longer prove that a number is not in use: new ranges are handed out every week and start to work after about half a year.
    private let day: Int, made: Int
    private var fresh: Bool { day - made <= 120 }
    let english: Bool
    var asOf: String { model.asof }

    static func officials(_ folder: URL) throws -> [String: Official] {
        var all: [String: Official] = [:]
        for l in String(decoding: try Data(contentsOf: folder.appendingPathComponent("official.tsv")), as: UTF8.self).split(separator: "\n") {
            let f = l.split(separator: "\t", omittingEmptySubsequences: false).map(String.init)
            all[f[0]] = Official(kind: Official.Kind(rawValue: f[1])!, name: f[2], site: f[3], month: f[4], topic: f[5])
        }
        return all
    }

    /// `today` = day number the complaint windows count back from; by default today, or the day after the newest data when those are older.
    /// `home` = the provinces this phone is in, see `home(_:)`; nil when that is not known or of no use.
    init(folder: URL, complaints: Complaints, today: Int? = nil, english: Bool = false, home: Set<String>? = nil) throws {
        func data(_ name: String) throws -> Data { try Data(contentsOf: folder.appendingPathComponent(name), options: .alwaysMapped) }
        func lines(_ name: String) throws -> [Substring] { String(decoding: try data(name), as: UTF8.self).split(separator: "\n", omittingEmptySubsequences: false) }
        day = today ?? Complaints.day(Date())
        blocks = try data("blocks.bin"); combos = try data("combos.bin"); shops = try data("shops.bin"); american = try NumberSet(file: folder.appendingPathComponent("us.bin")); clinics = try NumberSet(file: folder.appendingPathComponent("med.bin")); self.home = home; self.complaints = complaints; self.today = today ?? complaints.today()
        holders = try lines("holders.txt"); cities = try lines("cities.txt"); prefixes = Set(try lines("prefixes.txt"))
        var a: [String: (country: String, place: String, opens: Int?)] = [:]
        for l in try lines("areas.txt") where !l.isEmpty { let f = l.split(separator: "\t", omittingEmptySubsequences: false); a[String(f[0])] = (String(f[1]), String(f[2]), Int(f[3])) }
        areas = a
        officials = try Self.officials(folder)
        var near: [String: (zh: String, en: String)] = [:]
        for l in try lines("centres.tsv") where !l.isEmpty { let f = l.split(separator: "\t", omittingEmptySubsequences: false).map(String.init); near[f[0]] = (f[2], f[1]) }
        centres = near
        model = try JSONDecoder().decode(Model.self, from: try data("model.json"))
        made = Complaints.time(model.asof + "T00:00:00.000Z").map { Complaints.day($0, TimeZone(secondsFromGMT: 0)!) } ?? 0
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
            return Block(type: String(UnicodeScalar(raw[p])), area: area, holder: Holder(line: f[0], brand: f[1], groupCA: f[2], groupUS: f[3], recordingCA: Double(f[4])!, recordingUS: Double(f[5])!, centre: Double(f[6])!), city: String(cities[c]), opened: Int(raw[p + 7]))
        }
    }

    /// The area code, if it works today.
    private func area(_ code: String) -> (country: String, place: String, opens: Int?)? { areas[code].flatMap { $0.opens ?? 0 <= day ? $0 : nil } }

    // MARK: The card

    /// True for a number that can ring and that no organisation on our own list has published: worth a look on the web.
    func asks(_ digits: String) -> Bool {
        let d = digits.utf8.map { Int($0) - 48 }, area = String(digits.prefix(3))
        guard d.count == 10, d.allSatisfy({ (0...9).contains($0) }), officials[digits] == nil else { return false }
        if Self.tollFree.contains(area) { return true }
        guard Self.abroad[area] == nil else { return false }
        guard let known = self.area(area) else { return !fresh }
        return !known.place.isEmpty && (known.country != "CANADA" || block(Self.slot(d)) != nil || prefixes.contains(digits.prefix(6)) || !fresh || known.opens != nil)
    }

    /// `digits`: ten digits. `listed`: who the map, a government list or a website says holds the number. `calls`/`today`: how often this number has rung this phone. `online`: what the web said; counts only where our own tables do not know the owner.
    /// `near`: a saved number of this phone that stands close by.
    func card(_ digits: String, listed entry: NameList.Entry? = nil, label: Row? = nil, calls: Int = 1, today: Int = 1, online: Online? = nil, near saved: Saved.Near? = nil) -> Card? {
        let d = digits.utf8.map { Int($0) - 48 }
        guard d.count == 10, d.allSatisfy({ (0...9).contains($0) }) else { return nil }
        func say(_ zh: String, _ en: String) -> String { english ? en : zh }
        let area = String(digits.prefix(3)), prefix = digits.prefix(6), tollFree = Self.tollFree.contains(area)
        let shown = (tollFree ? "1 " : "") + "(\(area)) \(digits.dropFirst(3).prefix(3))-\(digits.suffix(4))"
        let known = self.area(area), region: Region = tollFree ? .tollFree : known?.country == "CANADA" ? .ca : .us

        if let far = Self.abroad[area] {        // looks North American, is not
            var rows = [Row(label: say("区号 ", "Area code ") + area, value: say(far.0, far.1), times: "")]
            let mine = complaints.reports(digits, self.today), near = complaints.numbers(String(digits.prefix(7)), self.today), month = near.month - (mine.month > 0 ? 1 : 0), year = near.year - (mine.year > 0 ? 1 : 0)
            if Self.oneRing.contains(area) { rows.append(Row(label: say("美国 FTC 警告", "FTC warning"), value: say("常见响一声骗回拨", "One-ring call-back trick"), times: "")) }
            if mine.year > 0 { rows.append(Row(label: say("这个号码被投诉", "This number reported"), value: say("一年 \(mine.year) 次", "\(mine.year) this year"), times: "")) }
            rows.append(Row(label: say("同号段投诉", "Similar numbers reported"), value: month > 0 ? say("30 天 \(month) 个", "\(month) in 30 days") : year > 0 ? say("一年 \(year) 个", "\(year) this year") : say("一年内没有", "None this year"), times: ""))
            return special(say(far.0 + "的号码", "From " + far.1), say("回拨按国际长途收费", "Calling back costs international rates"), shown, rows, say("国外号码数据太少，不猜", "Too little data abroad, so no guess"), label, calls, today)
        }

        if let known, known.place.isEmpty, !tollFree {
            let s = Self.special[area] ?? (known.country == "CANADA" ? ("加拿大不分地区的号码", "Canadian number without a city", "不属于任何城市", "Not tied to any city") : ("美国不分地区的号码", "US number without a city", "不属于任何城市", "Not tied to any city"))
            return special(say(s.0, s.1), say(s.2, s.3), shown, [Row(label: say("区号 ", "Area code ") + area, value: say(s.0, s.1), times: "")], say("这种号码没有来电数据，不猜", "No call data for these, so no guess"), label, calls, today)
        }

        let official = officials[digits], vouched = official?.kind == .calls || official?.kind == .line
        let slot = Self.slot(d), b = block(slot), mine = complaints.reports(digits, self.today), near = complaints.numbers(String(digits.prefix(7)), self.today)
        let month = near.month - (mine.month > 0 ? 1 : 0), year = near.year - (mine.year > 0 ? 1 : 0), wide = complaints.numbers(String(prefix), self.today).month - near.month
        // `entry` may name the owner, or only say which web page prints the number.
        let listed = entry?.source == .seen ? nil : entry, printer = official == nil && entry?.source == .seen ? entry!.site : nil
        let beside = b == nil || b!.type == "M" || tollFree ? nil : saved       // mobile and toll-free numbers are handed out one by one: neighbours have nothing to do with each other
        let onMap = region == .us ? american.contains(digits) : nil, clinic = onMap == true && clinics.contains(digits), printed = printer != nil || listed?.source == .site       // printed: our own index of web pages has the number
        var stores = slot.map { Int(shops[shops.startIndex + $0]) } ?? 0
        if onMap == true || listed.map({ $0.source != .site }) == true { stores = max(stores - 1, 0) }
        let prior = tollFree ? (0.40, 0.60, 0.0) : (0.25, 0.35, 0.40)

        // 0. What the web said.
        var looked: Bool?, lookUp: [Row] = [], blamed = (host: "", times: 0)       // true = somebody names the owner, false = nobody does, nil = no answer, or none to rely on; blamed: what a site that collects reports says
        var owner: (name: String, headline: String, note: String)?, imitated = false, site = ""       // imitated: the owner is of a kind whose numbers scammers like to copy; site: the page that names the owner
        /// How common something is among ordinary calls, which are partly from businesses and partly from people.
        func ordinary(_ shop: Double, _ person: Double) -> Double { (prior.1 * shop + prior.2 * person) / (prior.1 + prior.2) }
        if listed == nil, official == nil, let online {
            let usual = ordinary(Self.printed.shop, Self.printed.person)
            func row(_ value: String) -> Row {
                Row(label: say("刚上网查", "On the web"), value: value, times: times(looked.map { $0 ? Self.printed.spam / usual : (1 - Self.printed.spam) / (1 - usual) }))
            }
            switch online {
            case .web(let t):
                looked = t.sites > 0
                var found = t.sites == 0 ? say("没有网页写它是谁", "No owner found") : say("\(t.host ?? "") 上有它", "\(t.host ?? "") lists it")
                if let name = t.name, let host = t.host {
                    switch lent(name, t) {
                    case nil:
                        owner = (name, name, t.own ? say("它的网站印着这个号码：", "Printed on its website: ") + host : say("网上这样写：", "As written on ") + host)
                        site = host
                        found = say("\(t.sites) 个网站写着它", t.sites == 1 ? "Named on 1 site" : "Named on \(t.sites) sites")
                    case true?:
                        owner = (name, name, say("骗子常冒用这类号码", "Scammers often spoof numbers like this"))
                        imitated = true
                    case false?:        // may be a trap, may be an honest page that lists the real number
                        looked = nil
                        owner = (name, say("有网页写它是 ", "Listed as ") + name, say("不是它自己的网站写的，没核实", "Not on its own website, not checked"))
                    }
                }
                lookUp = [row(found)]
                if let host = t.reported { blamed = (host, t.reports); lookUp.append(Row(label: say("举报网站上有它", "On a report site"), value: host + (t.reports > 1 ? say("，\(t.reports) 次", ", \(t.reports) times") : ""), times: "")) }
            case .map(let name):
                looked = true
                imitated = lent(name, WebTrace()) != nil
                owner = (name, name, imitated ? say("苹果地图这样登记，骗子常冒用", "On Apple Maps, often spoofed by scammers") : say("苹果地图这样登记", "As listed on Apple Maps"))
                lookUp = [row(say("苹果地图上有它", "Apple Maps lists it"))]
            case .failed: lookUp = [row(say("没连上", "No connection"))]
            case .asking: lookUp = [row(say("正在查", "Searching"))]
            }
        }

        // 1. Which group each fact falls in, and what it is worth.
        let m = model.seg[region.rawValue]!, proved = fresh && known?.opens == nil, kind = tollFree ? area : b?.type ?? (proved ? "none" : "new")       // new: perhaps handed out since our table was made, which speaks neither for nor against it
        let heatBin = Self.bin(month, [0, 1, 2, 4], ["0", "1", "2", "3-4", "5+"]), yearBin = Self.bin(year - month, [0, 1, 3, 9], ["0", "1", "2-3", "4-9", "10+"]), amount = Self.bin(stores, [0, 4, 19, 59], ["0", "1-4", "5-19", "20-59", "60+"]), opened = b?.opened ?? 0
        let shopBin = region != .ca ? amount : kind + " " + (stores == 0 ? "0 " + ["old", "2012", "2020"][opened] : amount)
        let outside = home.flatMap { home in region == .ca ? b.flatMap { $0.area.isEmpty ? nil : !home.contains($0.area) } : nil }       // from another province than the phone
        let facts = [("heat", heatBin), ("year", yearBin), ("wide", Self.bin(wide, [0, 1, 2, 4, 9], ["0", "1", "2", "3-4", "5-9", "10+"])), ("shops", shopBin), ("neat", String(Self.neat(d))), ("kind", kind),
                     ("holder", region == .ca ? b?.holder.groupCA ?? "~1" : region == .us ? b?.holder.groupUS ?? "~1" : "~1")]
        func score(_ group: String) -> Double? {
            guard let start = m.b[group], let w = m.w[group] else { return nil }
            var s = 0.0
            for (name, value) in facts { s += w[name]?[value] ?? 0 }
            s += start
            // Three reports or more on such a site weigh no more than one complaint in our own table: what they are really worth is not measured.
            if mine.year > 0 { s += mine.year == 1 ? 4.0 : 5.3 } else if blamed.times >= 3 { s += 4.0 }
            if vouched || onMap == true || (listed != nil && !printed) { s += group == "biz" ? -3.4 : 1.6 } else if onMap == false, group == "biz" { s += 0.55 }
            // Two numbers of one organisation stand in the same hundred in 4 of 100 cases, in the same thousand in 7; a complained number stands so close to one of 200 saved ones in 2 and 60 of 100,000 (neighbours.py). Taken for much less than that: ten times and three times.
            if let beside, group == "biz" { s -= beside.close ? log(10) : log(3) }
            if let outside {
                let l = Self.local, own = group == "biz" ? l.shop : l.person
                s += outside ? log((1 - l.spam) / (1 - own)) : log(l.spam / own)
            }
            // A page in our own index is worth as much as a page found just now: honest numbers stand there 5 to 40 times as often as complained ones (exam3.py), numbers of the map 27 times.
            if let looked = printed ? true : looked, printed || onMap != true, !(printed && vouched) {
                // One complaint against a number whose owner is known: in half a year of real complaints only 1.3 times as common in spam as among shops (joint.py). Multiplying the two clues as if they had nothing to do with each other gives 5 to 6; so the owner then counts as much as one on the map.
                // Toll-free numbers: 4 times, which multiplying gets right. From the second complaint on: 20 times and more, right as well.
                let p = Self.printed, own = group == "biz" ? p.shop : p.person, once = !tollFree && (mine.year == 1 || (mine.year == 0 && blamed.times >= 3))
                s += !looked ? log((1 - p.spam) / (1 - own)) : once ? (group == "biz" ? -3.4 : 1.6) : log(p.spam / own)
            }
            return s
        }

        // 2. Four shares that add up to one: spam, call centre, office, person. A call centre is told apart where nobody we know has the number, in Canada. Whoever rings from a toll-free number is a call centre or spam. Elsewhere its share stays nought: it would be a guess.
        let open = region == .ca && official == nil && listed == nil && owner == nil, next = open ? centres[String(digits.prefix(8))] : nil
        let shopScore = score("biz") ?? 0, personScore = score("ppl") ?? 0
        var share: [Double] = [prior.0, 0, 0, 0]
        share[tollFree ? 1 : 2] = prior.1 * exp(-shopScore)
        if !tollFree { share[3] = prior.2 * exp(-personScore) }
        if open {
            let u = Self.unlisted, n = Self.nextDoor, offBook = printed ? 0 : Self.offBook
            func beside(_ share: Double) -> Double { next == nil ? 1 - share : share }
            // Complaints speak against a call centre as much as against an office: not one of 200 was ever complained about at the FCC.
            var clean = mine.year == 0 ? 0 : mine.year == 1 ? 4.0 : 5.3
            for (name, value) in facts.prefix(3) { clean += m.w["biz"]?[name]?[value] ?? 0 }
            let busy = kind == "M" ? 1 : model.busy[kind == "V" ? "V" : "L"]?[amount] ?? 1, rented = kind == "P" ? 0 : b?.holder.centre ?? 0
            share[0] = u.spam * beside(n.spam)
            share[1] = u.centre * beside(n.centre) * exp(-clean) * rented * busy
            share[2] = u.shop * beside(n.shop) * exp(-shopScore - offBook)
            share[3] = u.person * beside(n.person) * exp(-personScore)
        }
        let all: Double = share.reduce(0, +), p: [Double] = share.map { $0 / all }, top = p.firstIndex(of: p.max()!)!, t = Self.tenths(p)

        // Somebody complained about a number whose owner is known: the card says how both can be true, and the row says where the name stands. Bad neighbours alone are no reason to doubt it.
        let doubted = p[0] >= 0.5 && (mine.year > 0 || blamed.times >= 3) && !imitated && (owner.map { $0.headline == $0.name } ?? (listed.map { !$0.source.copied } ?? false)), many = mine.month >= 3
        let doubt = many ? say("30 天被投诉 \(mine.month) 次，打来的未必是它", "\(mine.month) complaints in 30 days; maybe not them") : say("号码是它的，打来的未必是它", "Their number, but maybe not their call")
        if doubted, !site.isEmpty { lookUp[0] = Row(label: lookUp[0].label, value: say("\(site) 上有它", "\(site) lists it"), times: lookUp[0].times) }

        // 3. Words.
        let holder = official != nil || listed != nil || owner != nil, missing = known == nil || (region == .ca && b == nil && !prefixes.contains(prefix) && known!.opens == nil)
        let unused = missing && fresh && official == nil, new = missing && !fresh && !holder        // nobody can hold it; or our table is too old to say so
        let pager = b?.type == "P" && !holder && onMap != true      // a block that belongs to a paging company
        let accused = !holder && !missing && !pager && onMap != true && (many || p[0] >= (mine.year > 0 ? Self.sure : Self.alone)) && (mine.year > 0 || beside?.close != true)
        let onList = clinic ? say("美国医疗机构登记册上有", "On the US health register") : say("公开地图上有这个号码", "On the public map of businesses")
        let headline: String, note: String
        if let official {
            headline = official.kind == .fake ? say("冒充 " + official.name + " 的号码", "Number faking " + official.name) : official.name
            switch official.kind {
            case .fake: note = say("它公开说，这是骗子的号码", "It says this is a scammer's number")
            case .never: note = say("它说从不用这个号码打给人", "It says it never calls from this number")
            case .copied: note = say("它警告过，骗子在冒用", "It warns that scammers spoof it")
            case .calls: note = say("它自己说会用这个号码打", "It says it calls from this number")
            case .line: note = say("官网上的电话，来电可能是冒用", "On its website; a caller may be spoofing it")
            }
        }
        else if unused { headline = say("这个号段没人在用", "Number not in use"); note = say("没分给任何电话公司，多半是伪造的", "Not assigned to a carrier; likely faked") }
        else if new { headline = say("查不到这个号段", "Unknown number range"); note = say("也可能是新开的", "It may be a new one") }
        else if pager { headline = say("寻呼机公司的号段", "Pager company's range"); note = say("寻呼机打不出电话，号码可能转给了手机", "Pagers cannot call; it may have moved to a phone") }
        else if many, !holder { headline = say("这个号码 30 天被投诉 \(mine.month) 次", "\(mine.month) complaints in 30 days"); note = onMap == true ? onList : "" }
        else if let listed {
            headline = listed.name
            switch listed.source {
            case .map: note = doubted ? doubt : listed.page ? say("地图和 Facebook 主页都这样写", "On the map and its Facebook page") : say("地图资料这样登记", "As listed on the map")
            case .register: note = doubted ? doubt : say("政府名单这样登记", "As listed in a public register")
            case .site, .seen: note = doubted ? doubt : say("它的网站印着这个号码：", "Printed on its website: ") + listed.site
            case .mapCopied: note = say("骗子常冒用这类号码", "Scammers often spoof numbers like this")
            case .directory: note = say("政府电话簿这样登记，骗子常冒用", "Government line, often faked by scammers")
            }
        }
        else if let owner { headline = owner.headline; note = doubted ? doubt : owner.note }
        else if blamed.times >= 3 { headline = say("网上有 \(blamed.times) 次举报", "\(blamed.times) reports online"); note = say("记在 ", "Listed on ") + blamed.host }
        else if accused { headline = say("九成以上像骚扰推销", "Likely spam"); note = "" }
        else if mine.year > 0 { headline = say("这个号码一年被投诉 \(mine.year) 次", mine.year == 1 ? "Reported once this year" : "Reported \(mine.year) times this year"); note = onMap == true ? onList : say("查不到是谁", "No owner found") }
        else if top == 1, p[1] >= 0.5 { headline = t[1] < 7 ? say("可能是呼叫中心", "Could be a call centre") : say(Self.share(p[1], t[1]) + "像呼叫中心", "Likely a call centre"); note = "" }
        else if clinic { headline = say("美国的诊所或医疗机构", "US clinic or health service"); note = onList }
        else if onMap == true, t[top] < 5 || top == 0 { headline = onList; note = "" }
        else if p[0] + (region == .ca ? p[1] : 0) >= 0.5 { headline = say("查不到是谁，小心", "Unknown, be careful"); note = "" }
        else if t[top] < 5 || top == 0 { headline = say("查不到是谁", "No owner found"); note = "" }
        else {
            let kinds = [("", ""), ("呼叫中心", "Likely a call centre"), ("店家或公司", "Likely a business"), ("私人电话", "Likely a person")]
            headline = say(Self.share(p[top], t[top]) + "像" + kinds[top].0, kinds[top].1)
            note = top == 2 && onMap == true ? onList : ""
        }

        var place = ""
        if region == .ca, let b, !b.area.isEmpty { place = say((Self.provinces[b.area] ?? b.area) + " " + b.city, "\(b.city), \(b.area)") }
        else if region == .us, known != nil { let s = b.map(\.area).flatMap { $0.isEmpty ? nil : $0 } ?? known!.place; place = say("美国" + (Self.states[s] ?? ""), s + ", USA") }

        var rows: [Row] = []
        if unused || new {
            let old = say("我们的表里没有", "Not in our table")
            rows = [Row(label: say("区号 ", "Area code ") + area, value: known.map { say(Self.provinces[$0.place]!, $0.place) } ?? (new ? old : say("没有这个区号", "No such area code")), times: "")]
            if known != nil { rows.append(Row(label: say("号段 ", "Prefix ") + "\(area)-\(digits.dropFirst(3).prefix(3))", value: new ? old : say("没分给电话公司", "Not assigned"), times: new ? "" : times(14))) }
        } else {
            let line = tollFree ? say("免费电话 ", "Toll-free ") + area : b.map { say($0.holder.line + "，", (Self.lines[$0.holder.line] ?? "") + ", ") + $0.holder.brand } ?? (proved ? say("没分给电话公司", "Not assigned") : say("我们的表里没有", "Not in our table"))
            let kindTimes = m.times["kind"]?[kind], both = m.times["kind|shops"]?[kind + "|" + shopBin], hot = month > 0 || year > 0
            let nearRow = Row(label: say("同号段投诉", "Similar numbers reported"), value: month > 0 ? say("30 天 \(month) 个", "\(month) in 30 days") : year > 0 ? say("一年 \(year) 个", "\(year) this year") : say("一年内没有", "None this year"),
                              times: times(month > 0 ? m.times["heat"]?[heatBin] : year > 0 ? m.times["year"]?[yearBin] : m.times["heat"]?["0"]))
            if mine.year > 0, !many || pager || holder { rows.append(Row(label: say("这个号码被投诉", "This number reported"), value: say("一年 \(mine.year) 次", "\(mine.year) this year"), times: times(mine.year == 1 ? 55 : 200))) }
            if hot { rows.append(nearRow) }
            rows.append(Row(label: say("号段", "Line type"), value: line, times: times(kindTimes)))
            let nobody = region != .ca || opened == 1 ? say("没有", "None") : opened == 0 ? say("没有（老号段）", "None (old range)") : say("没有（新号段）", "None (new range)")
            let rare = ordinary(Self.mapped.shop, Self.mapped.person), mapTimes = onMap.map { $0 ? Self.mapped.spam / rare : (1 - Self.mapped.spam) / (1 - rare) } ?? 1
            let itself = onMap == nil ? "" : onMap! ? say("，也有它", ", and this one") : say("，没有它", ", not this one")
            rows.append(Row(label: region == .ca ? say("同号段有主的", "Similar numbers listed") : say("同号段店家", "Similar numbers listed"),
                            value: stores == 0 ? (onMap == true ? say("只有它", "Only this one") : nobody) : region == .ca ? say("\(stores) 个", "\(stores)") : say("约 \(stores) 家", "about \(stores)") + itself,
                            times: times(both != nil && kindTimes != nil ? both! * mapTimes / kindTimes! : nil)))
            if !hot, mine.year == 0 { rows.append(nearRow) }
            if accused {        // what complainers heard; says nothing when spam is only a maybe
                let r = recording(near, region, b), pct = Self.percent(r >= 0.5 ? r : 1 - r)
                rows.append(Row(label: say("接起来多半是", "If you pick up"), value: r >= 0.5 ? say("录音（\(pct)）", "likely a recording (\(pct))") : say("真人推销（\(pct)）", "likely a live seller (\(pct))"), times: ""))
            }
            if let next, !pager { rows.insert(Row(label: say("最近的号码", "Nearest numbers"), value: say("是替 \(next.zh)打电话的", "call centre for \(next.en)"), times: ""), at: 0) }
            if pager { rows = rows.filter { $0.label == say("这个号码被投诉", "This number reported") } + [Row(label: say("号段", "Line type"), value: line, times: ""), nearRow] }
            let lineRow = Row(label: say("号段", "Line type"), value: line, times: times(kindTimes))
            let own = rows.filter { $0.label == say("这个号码被投诉", "This number reported") }
            if listed?.source.copied == true || imitated { rows = own + [nearRow, lineRow] }
            if let official {
                let y = official.month.prefix(4), m = Int(official.month.dropFirst(5)), when = y.isEmpty ? "" : m == nil ? say("，\(y) 年", ", \(y)") : say("，\(y) 年 \(m!) 月", ", \(official.month)")
                rows = [Row(label: say("出处", "Source"), value: official.site + when, times: "")]
                if let topic = Official.about[official.topic] { rows.append(Row(label: say("打来多半为了", "Calls are about"), value: say(topic.zh, topic.en), times: "")) }
                rows += own + [nearRow, lineRow]
            }
            if !place.isEmpty {
                let far = pager || listed?.source.copied == true || imitated || !(official == nil || vouched) ? nil : outside, l = Self.local, usual = ordinary(l.shop, l.person)
                rows.append(Row(label: far == true ? say("归属地（外省）", "Out of province") : say("归属地", "From"), value: place, times: times(far.map { $0 ? (1 - l.spam) / (1 - usual) : l.spam / usual })))
            }
            if let listed, listed.source == .site, doubted, official == nil { rows.insert(Row(label: say("它的网站", "Its website"), value: listed.site, times: ""), at: 0) }
        }
        // "No owner found" says nothing new, or the contrary, where the map or one of our own pages has the number.
        if looked == false, printer != nil || onMap == true { lookUp.removeFirst() }
        if !unused { rows.insert(contentsOf: lookUp, at: 0) }
        if let beside, !holder, !pager { rows.insert(Row(label: beside.close ? say("紧挨你存的号码", "Next to a contact") : say("跟你存的号码近", "Near a contact"), value: beside.name, times: ""), at: 0) }
        if let printer, owner == nil, !unused, !pager { rows.insert(Row(label: say("网页上", "On the web"), value: printer.isEmpty ? say("有网页印着它", "a page lists it") : say("\(printer) 上有它", "\(printer) lists it"), times: times(Self.printed.spam / ordinary(Self.printed.shop, Self.printed.person))), at: 0) }
        if let label { rows.insert(label, at: 0) }
        if calls > 1 { rows = Array(rows.prefix(label == nil ? 4 : 5)) + [called(calls, today)] }
        let names = [accused ? say("骚扰推销", "Spam") : say("说不准", "Unsure"), say("呼叫中心", "Call centre"), say("店家公司", "Business"), say("个人", "Person")], drawn: [Kind] = tollFree ? [.spam, .centre] : open ? [.spam, .centre, .shop, .person] : [.spam, .shop, .person]
        // Donations, surveys, debts: the organisation has said that its call centre rings from here.
        func shownAs(_ k: Kind) -> Kind { k == .spam && !accused ? .unsure : k == .shop && official?.kind == .calls && Official.about[official!.topic] != nil ? .centre : k }
        // Fake: nobody can hold the number, or its owner says it never calls from it. Named: an organisation says in public that it is a scammer's. Nine squares; one stays blank as always.
        // Real, but often copied: the number is genuine, the caller may not be, so there are no shares.
        let fake = unused || official?.kind == .never, copied = !fake && (listed?.source.copied == true && official == nil || official?.kind == .copied || imitated), named = official?.kind == .fake
        let parts = fake ? [Part(name: say("假号码", "Fake number"), tenths: 9, kind: .fake)] : named ? [Part(name: say("骗子号码", "Scammer's number"), tenths: 9, kind: .fake)] : pager || copied || new ? [] : drawn.map { k in Part(name: names[k == .spam ? 0 : shownAs(k).rawValue], tenths: t[k.rawValue], kind: shownAs(k)) }
        let blank = new ? say("号段表是 \(model.asof.prefix(7)) 的，不猜", "Our table is from \(model.asof.prefix(7)), so no guess") : pager ? say("寻呼机号段没有来电数据，不猜", "No call data for pagers, so no guess") : copied ? say("号码是真的，打来的人不一定是", "The number is real; the caller may not be") : ""
        return Card(headline: headline, note: note, number: shown, parts: parts, rows: rows, spam: p[0], centre: p[1], shop: p[2], person: p[3], showsParts: !parts.isEmpty, blank: blank, named: holder, copied: copied, accused: accused || fake || named,
                    careful: !holder && (mine.year > 0 || blamed.times >= 3 || p[0] + (region == .ca ? p[1] : 0) >= 0.5 && p[1] < 0.5 && onMap != true) || doubted || copied || pager || new)
    }

    /// A number that belongs to no ordinary subscriber in Canada or the United States.
    private func special(_ headline: String, _ note: String, _ number: String, _ rows: [Row], _ blank: String, _ label: Row?, _ calls: Int, _ today: Int) -> Card {
        Card(headline: headline, note: note, number: number, parts: [], rows: (label.map { [$0] } ?? []) + rows + (calls > 1 ? [called(calls, today)] : []), spam: 0, centre: 0, shop: 0, person: 0, showsParts: false, blank: blank)
    }

    func called(_ calls: Int, _ today: Int) -> Row {
        Row(label: english ? "Called you" : "打给你", value: today > 1 ? (english ? "\(today) times today" : "今天第 \(today) 次") : (english ? "\(calls) times" : "第 \(calls) 次"), times: "")
    }

    /// Of the complaints about calls like this one, the share that were a recording.
    private func recording(_ near: (month: Int, year: Int, recordings: Int, heard: Int), _ region: Region, _ b: Block?) -> Double {
        let base = region == .tollFree || b == nil ? (model.rec["\(region.rawValue)|none"] ?? 0.6) : region == .ca ? b!.holder.recordingCA : b!.holder.recordingUS
        return (Double(near.recordings) + 4 * base) / (Double(near.heard) + 4)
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

    static let tollFree: Set<String> = ["800", "888", "877", "866", "855", "844", "833"]
    private static let oneRing: Set<String> = ["268", "284", "473", "664", "649", "767", "809", "829", "849", "876"]
    private static let lines = ["网络电话": "Internet phone", "手机": "Mobile", "固话": "Landline", "手机或固话": "Mobile or landline", "企业线路": "Business line", "固话或网络电话": "Landline or internet", "网络批发号": "Wholesale internet line", "寻呼机": "Pager", "卫星电话": "Satellite phone"]
    /// Area codes that belong to no place, with what the numbering office (nanpa.com) says they are for.
    private static let special: [String: (String, String, String, String)] = ["900": ("收费热线", "Premium-rate line", "回拨会另外收费", "Calling back costs extra"), "710": ("美国政府专用区号", "US government code", "不属于任何城市", "Not tied to any city"), "700": ("长途电话公司自用的区号", "Long-distance carrier code", "不属于任何城市", "Not tied to any city")]
    private static let provinces = ["BC": "卑诗省", "AB": "阿省", "SK": "萨省", "MB": "曼省", "ON": "安省", "QC": "魁省", "NB": "新不伦瑞克", "NS": "新斯科舍", "PE": "爱德华王子岛", "NL": "纽芬兰", "YT": "育空", "NT": "西北地区", "NU": "努纳武特"]
    private static let states = ["AL": "阿拉巴马", "AK": "阿拉斯加", "AZ": "亚利桑那", "AR": "阿肯色", "CA": "加州", "CO": "科罗拉多", "CT": "康涅狄格", "DE": "特拉华", "DC": "华盛顿特区", "FL": "佛罗里达", "GA": "乔治亚", "HI": "夏威夷", "ID": "爱达荷", "IL": "伊利诺伊", "IN": "印第安纳", "IA": "爱荷华", "KS": "堪萨斯", "KY": "肯塔基", "LA": "路易斯安那", "ME": "缅因", "MD": "马里兰", "MA": "麻省", "MI": "密歇根", "MN": "明尼苏达", "MS": "密西西比", "MO": "密苏里", "MT": "蒙大拿", "NE": "内布拉斯加", "NV": "内华达", "NH": "新罕布什尔", "NJ": "新泽西", "NM": "新墨西哥", "NY": "纽约州", "NC": "北卡", "ND": "北达科他", "OH": "俄亥俄", "OK": "俄克拉何马", "OR": "俄勒冈", "PA": "宾州", "PR": "波多黎各", "RI": "罗德岛", "SC": "南卡", "SD": "南达科他", "TN": "田纳西", "TX": "德州", "UT": "犹他", "VT": "佛蒙特", "VA": "弗吉尼亚", "WA": "华盛顿州", "WV": "西弗吉尼亚", "WI": "威斯康星", "WY": "怀俄明", "AS": "美属萨摩亚", "GU": "关岛", "VI": "美属维尔京群岛", "MP": "北马里亚纳"]
    private static let abroad: [String: (String, String)] = ["242": ("巴哈马", "Bahamas"), "246": ("巴巴多斯", "Barbados"), "264": ("安圭拉", "Anguilla"), "268": ("安提瓜", "Antigua"), "284": ("英属维尔京群岛", "British Virgin Islands"), "345": ("开曼群岛", "Cayman Islands"), "441": ("百慕大", "Bermuda"), "473": ("格林纳达", "Grenada"), "649": ("特克斯和凯科斯群岛", "Turks & Caicos"), "658": ("牙买加", "Jamaica"), "664": ("蒙特塞拉特", "Montserrat"), "721": ("圣马丁", "Sint Maarten"), "758": ("圣卢西亚", "St. Lucia"), "767": ("多米尼克", "Dominica"), "784": ("圣文森特", "St. Vincent"), "809": ("多米尼加", "Dominican Republic"), "829": ("多米尼加", "Dominican Republic"), "849": ("多米尼加", "Dominican Republic"), "868": ("特立尼达和多巴哥", "Trinidad & Tobago"), "869": ("圣基茨和尼维斯", "St. Kitts & Nevis"), "876": ("牙买加", "Jamaica")]
}
