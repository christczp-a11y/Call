import Foundation

/// What public web pages say about a number: whose it is, and whether it stands on a list of reported numbers. Reads the answer of a search service; asks nothing itself.
struct WebTrace: Equatable {
    struct Page: Equatable { let host: String, path: String, title: String, text: String }
    /// The name of the business or organisation, nil when no page says it clearly.
    var name: String?
    /// The site the name comes from.
    var host: String?
    /// The site is the owner's own. False for a register, a directory or somebody else's page.
    var own = false
    /// How many different sites print the number. Lists of reported numbers do not count: anybody's number can end up there.
    var sites = 0
    /// A site that lists the number as reported, and how often.
    var reported: String?, reports = 0

    // MARK: The question

    static let service = URL(string: "https://mcp.parallel.ai/mcp")!
    /// The number and nothing else about the call or the phone.
    static func question(_ digits: String) -> Data {
        let a = digits.prefix(3), b = digits.dropFirst(3).prefix(3), c = digits.suffix(4)
        let ask: [String: Any] = ["objective": "Which business or organisation has the phone number (\(a)) \(b)-\(c)?", "search_queries": ["(\(a)) \(b)-\(c)", "\(a)-\(b)-\(c)"]]
        return try! JSONSerialization.data(withJSONObject: ["jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": ["name": "web_search", "arguments": ask]] as [String: Any])
    }

    enum Problem: Error { case refused, unreadable }

    /// The service answers in "data:" lines or in plain JSON; the pages stand inside as text.
    static func pages(_ answer: Data) throws -> [Page] {
        let lines = String(decoding: answer, as: UTF8.self).split(whereSeparator: \.isNewline).filter { $0.hasPrefix("data:") }.map { Data($0.dropFirst(5).utf8) }
        for part in lines.isEmpty ? [answer] : lines {
            guard let reply = (try? JSONSerialization.jsonObject(with: part)) as? [String: Any] else { continue }
            if reply["error"] != nil { throw Problem.refused }
            guard let result = reply["result"] as? [String: Any], let content = result["content"] as? [[String: Any]] else { continue }
            if result["isError"] as? Bool == true { throw Problem.refused }
            for c in content { if let t = c["text"] as? String, let found = pages(inside: t) { return found } }
        }
        throw Problem.unreadable
    }
    static func pages(inside text: String) -> [Page]? {
        guard let all = (try? JSONSerialization.jsonObject(with: Data(text.utf8))) as? [String: Any], let list = all["results"] as? [[String: Any]] else { return nil }
        return list.compactMap { r in
            guard let address = r["url"] as? String, let url = URLComponents(string: address), var host = url.host?.lowercased() else { return nil }
            if host.hasPrefix("www.") { host.removeFirst(4) }
            let title = plain(r["title"] as? String ?? "").split(whereSeparator: \.isWhitespace).joined(separator: " ")
            // The title often comes again as the first line of the text.
            let body = plain((r["excerpts"] as? [String] ?? []).joined(separator: "\n")).split(omittingEmptySubsequences: false, whereSeparator: \.isNewline).filter { $0.split(whereSeparator: \.isWhitespace).joined(separator: " ") != title }
            return Page(host: host, path: url.path.lowercased(), title: title, text: body.joined(separator: "\n"))
        }
    }

    // MARK: Reading

    private struct Claim { let name: String, page: Page, own: Bool, trust: Double }

    static func read(_ digits: String, _ pages: [Page]) -> WebTrace {
        var trace = WebTrace()
        let printed = pages.compactMap { p in place(of: digits, in: p).map { (page: p, at: $0) } }, real = printed.filter { !aboutNumbers($0.page, digits) && !classified($0.page) }
        let lists = printed.filter { aboutNumbers($0.page, digits) }.map { (host: $0.page.host, times: reports($0.page, $0.at, digits)) }
        if let most = lists.max(by: { $0.times < $1.times }), most.times > 0 { trace.reported = most.host; trace.reports = most.times }
        let sites = Dictionary(grouping: real) { site($0.page.host) }, titles = real.flatMap { names(in: $0.page.title) }
        trace.sites = sites.count
        var claims: [Claim] = []
        for (rank, r) in real.enumerated() {
            let home = site(r.page.host), brand = brand(home, titles, pages.filter { site($0.host) == home })
            for (name, own, trust) in owners(on: r.page, r.at, digits, brand, again: sites[home]!.count > 1) { claims.append(Claim(name: name, page: r.page, own: own, trust: trust - Double(rank) * 0.05)) }
        }
        // Several sites that give the same name are worth more than one, whoever they are.
        func weight(_ c: Claim) -> Double { c.trust + 0.7 * Double(min(2, Set(claims.filter { same($0.name, c.name) }.map { site($0.page.host) }).subtracting([site(c.page.host)]).count)) }
        if let best = claims.max(by: { weight($0) < weight($1) }) {
            let shown = claims.first { $0.own && same($0.name, best.name) } ?? best
            trace.name = tidy(shown.name); trace.host = shown.page.host; trace.own = shown.own
        } else { trace.host = real.first?.page.host }
        return trace
    }

    /// All ten digits together, written as phone numbers are written.
    private static func written(_ d: String) -> String {
        let a = d.prefix(3), b = d.dropFirst(3).prefix(3), c = d.suffix(4), gap = #"[\s.\-\u2010-\u2015\\/]*"#
        return "(?<![0-9])(?:\\+?1\(gap))?\\(?\(a)\\)?\(gap)\(b)\(gap)\(c)(?![0-9])"
    }
    private static func place(of d: String, in page: Page) -> Range<String.Index>? {
        let rule = written(d)
        var from = page.text.startIndex, abroad = false
        while let r = page.text.range(of: rule, options: .regularExpression, range: from..<page.text.endIndex) {
            if !foreign(page.text[..<r.lowerBound]), ours(page.text[r], on: page) { return r }
            abroad = true; from = r.upperBound
        }
        guard !abroad, let r = page.title.range(of: rule, options: .regularExpression), ours(page.title[r], on: page) else { return nil }
        return page.text.startIndex..<page.text.startIndex
    }
    /// The same ten digits can be somebody's number in another country: Medellín's area code is 604 as well, and Mexico's free numbers begin with 800.
    /// A number is one of ours when it has the 1 in front, stands on a site of ours or beside a postcode or ZIP code, or when an English or French page writes it as we do: 555-0100, 555.0100. Measured on 141 files of the public web archive: of the others about every fourth is foreign.
    private static func ours(_ number: Substring, on page: Page) -> Bool {
        let p = page.host.split(separator: "."), end = p.last.map(String.init) ?? ""
        if number.first == "1" || number.first == "+" || ["ca", "us", "gov", "edu", "mil"].contains(end) { return true }
        if (page.title + "\n" + page.text).range(of: #"\b[ABCEGHJ-NPRSTVXY][0-9][A-Z][ \u00A0-]?[0-9][A-Z][0-9]\b|\b(A[KLRZ]|C[AOT]|D[CE]|FL|GA|HI|I[ADLN]|K[SY]|LA|M[ADEINOST]|N[CDEHJMVY]|O[HKR]|P[AR]|RI|S[CD]|T[NX]|UT|V[AT]|W[AIVY])[,\s]+[0-9]{5}\b"#, options: .regularExpression) != nil { return true }
        let abroad = end.count == 2 && (!["co", "io", "me", "tv", "cc", "ai", "fm", "to", "ly", "gg", "ws", "vc", "im", "sh"].contains(end) || p.count > 2 && ["com", "gov", "edu", "org", "net"].contains(p[p.count - 2]))
        guard !abroad, language(page.title + "\n" + page.text) else { return false }
        return number.range(of: #"[0-9]{3}[.\-\u2010-\u2015][0-9]{4}$"#, options: .regularExpression) != nil || NumberFacts.tollFree.contains(String(number.filter(\.isNumber).prefix(3)))
    }
    /// English, French or too short to tell. No for a page in Spanish, Portuguese, German, Italian, Dutch, Indonesian or in letters that are not ours.
    private static func language(_ text: String) -> Bool {
        var near = 0, far = 0
        for w in words(String(text.prefix(6000))) {
            if home.contains(w) { near += 1 } else if away.contains(w) { far += 1 } else if let c = w.unicodeScalars.first, c.value > 0x24F { far += 1 }
        }
        return far < 4 || near >= far
    }
    private static let home: Set<String> = ["the", "and", "of", "our", "your", "with", "for", "you", "we", "are", "les", "des", "et", "du", "nous", "vous", "pour", "est", "une", "dans", "sur", "votre", "notre"]
    private static let away: Set<String> = ["el", "los", "las", "del", "por", "con", "una", "y", "su", "para", "os", "em", "uma", "da", "dos", "seu", "der", "die", "und", "mit", "das", "ist", "von", "auf", "di", "che", "della", "sono", "alla", "het", "een", "voor", "niet", "yang", "untuk", "dengan", "kami", "ini"]
    /// The same ten digits after another country's code are another number: "+49 (0) 431 880-5084", "+7 705 653 4110"
    private static func foreign(_ before: Substring) -> Bool {
        before.suffix(14).range(of: #"(\+|(?<![0-9])00)\s?\(?(?!1(?![0-9]))[1-9][0-9]{0,2}\)?[\s.\-\u2010-\u2015\\/]*(\(0\))?[\s.\-\u2010-\u2015\\/]*$"#, options: .regularExpression) != nil
    }

    /// Pages that collect numbers: complaint lists, area codes, look-up services, sellers of numbers, directories of people, stories about scams. They name no owner, or a private person.
    private static func aboutNumbers(_ page: Page, _ digits: String) -> Bool {
        let subject = page.path + " " + page.title
        if page.title.range(of: #"(?i)area code \d{3}|\b\d{3} area code|reverse (phone|lookup)|phone (number )?lookup|caller id|who(se number| call(s|ed))|who is (this |calling from )?\(?\d{3}|(reports|comments) (for|about|on) \(?\d{3}|received call|reported numbers|(stop|block) calls|calls? from \(?\d{3}|(?<!\d)\d{3}-\d{3}(?!-?\d)|\b(buy|available|vanity)\b.*\bnumber"#, options: .regularExpression) != nil
            || subject.range(of: #"(?i)\bscams?\b|scamtracker|\bspam|robo-?call|\barnaque|\.(csv|tsv|xlsx?|json|xml)( |$)"#, options: .regularExpression) != nil { return true }
        if directories.contains(site(page.host)) { return false }
        if page.host.range(of: #"caller|callfilter|callingyou|calls?\.|phone|800notes|lookup|numlook|number|whocall|spam|scam|robocall|robokiller|nomorobo|youmail|dialer|trustornah|canadial|fullreveal|tellows|shouldianswer|whitepages|peoplesearch|411\.|spokeo|radaris|beenverified|anywho|thatsthem|canadapages|clustrmaps|ringboost|tollfree"#, options: .regularExpression) != nil { return true }
        // The number itself is what the page is about: any look-up site, also one never seen before. Its address is nothing but the number, or people complain on it.
        if page.path.split(separator: "/").contains(where: { $0.range(of: "^" + written(digits) + #"(\.[a-z]+)?$"#, options: .regularExpression) != nil }) { return true }
        return subject.range(of: written(digits), options: .regularExpression) != nil
            && (subject + "\n" + page.text).range(of: #"(?i)complain|\breported\b|\breports? (for|of|about|from)\b|user reports?|spam|scam|robo-?call|caller|who called|look ?up|telemarket|unwanted|nuisance|unsafe"#, options: .regularExpression) != nil
    }
    /// How often the number was reported, as the site says it: next to the number in a list, anywhere on a page of its own. 0 when it does not say.
    private static func reports(_ page: Page, _ at: Range<String.Index>, _ digits: String) -> Int {
        func times(_ text: String, _ rule: String) -> Int? {
            text.range(of: rule, options: .regularExpression).flatMap { Int(text[$0].prefix { $0.isNumber || $0 == "," }.filter(\.isNumber)) }
        }
        let count = #"(?<![0-9,.\-])[1-9][0-9]{0,2}(,[0-9]{3})*"#
        guard (page.path + " " + page.title).range(of: written(digits), options: .regularExpression) != nil else { return times(String(page.text[at.lowerBound...].prefix(130)), "(?i)" + count + #" (complaint|report)s?\b"#) ?? 0 }
        let rule = "(?i)" + count + #"((?= times?\b)(?<=reported [0-9,]{1,7})| ([a-z/]+ ){0,3}(complaint|report)s?\b)"#
        return times(page.title, rule) ?? times(page.text, rule) ?? 0
    }
    /// Somebody sells a used car: a private person's name, and none of our business.
    private static func classified(_ page: Page) -> Bool {
        (page.host + page.path + " " + page.title).range(of: #"(?i)vendeur|\bseller\b|annonce|classified|craigslist|kijiji|marketplace|for sale by owner"#, options: .regularExpression) != nil
    }

    // MARK: The name

    /// The names this page offers for the number, and how far to trust each.
    private static func owners(on page: Page, _ at: Range<String.Index>, _ digits: String, _ brand: String?, again: Bool) -> [(String, Bool, Double)] {
        let host = site(page.host), parts = names(in: page.title), others = phones(page.text), above = String(page.text[..<at.lowerBound].suffix(900))
        if host == "hhs.gov" {      // the American register of clinics; a person's own entry is left out
            guard page.text.contains("NPI-2 Organization"), let line = page.text.split(whereSeparator: \.isNewline).first(where: { $0.hasPrefix("> ") && !generic(String($0)) }) else { return [] }
            return [(String(line.dropFirst(2)), false, 2.1)]
        }
        if page.host == "canada.ca" {      // not the registers of companies on other machines of canada.ca
            let office = page.path.split(separator: "/").lazy.compactMap { departments[String($0)] }.first
            return [(office ?? "Government of Canada", true, 3)]
        }
        if profiles.contains(host), let first = parts.first, !category(first) { return [(first, false, 2.4)] }
        var out: [(String, Bool, Double)] = []
        let listing = directories.contains(host) || page.host.range(of: "annuaire|directory|directories|yellow|registry|npi|opengov|repertoire|bottin|companies|contractors|providers|chamber", options: .regularExpression) != nil
            || page.path.range(of: #"annuaire|director|yellow|registry|npi|member|membre|commerce|/biz|/bus/|compan|firm|profile|organi[sz]ation|provider|entrepreneur|contractor|broker|courtier|repertoire|bottin|/stores?/"#, options: .regularExpression) != nil
        // Not on a page that hands out other people's numbers: the tax office's at an accountant's.
        let depth = page.path.split(separator: "/").count
        let guest = parts.first { $0 != brand && words($0).count <= 4 && $0.range(of: office, options: .regularExpression) != nil }
        if let guest { out.append((guest, false, 2.2)) }
        let theirs = depth == 0 || depth == 1 && others <= 4 || (page.path + " " + page.title).range(of: "(?i)contact|about|propos|joindre|location|privacy|terms", options: .regularExpression) != nil || page.text.range(of: "@" + host, options: .caseInsensitive) != nil
        // The owner's own site: its name spells the web address, and the page is one where people put their own number.
        if let brand, theirs || again, !listing, guest == nil, others <= 12 { out.append((brand, true, theirs ? (others <= 4 ? 3 : 2.7) : 2.4)) }
        // A page about one business on another site: its title names the business, and the name comes again above the number.
        let titled = page.title.filter(\.isNumber).contains(digits)
        if let subject = parts.first(where: { $0 != brand && fits($0) && !category($0) && (titled || stands($0, in: above)) }) { out.append((subject, false, titled || listing || brand == nil ? 2.6 : 1.5)) }
        // A list: the name in the same row or line, or the closest one above.
        if let near = nameAbove(above, page.title), near != brand { out.append((near, false, listing ? 2 : 1.6)) }
        if brand == nil, theirs, !listing, guest == nil, others <= 4 { out.append((page.host, true, 1.2)) }
        return out
    }

    /// The name of a site: out of the titles of its pages, what others call it, or its headings, whatever spells its web address best.
    private static func brand(_ site: String, _ titles: [String], _ pages: [Page]) -> String? {
        let label = String(site.prefix { $0 != "." }.filter(\.isLetterOrDigit)), enough = label.count <= 5 ? 0.75 : 0.5
        func best(_ names: [String], _ enough: Double) -> String? {
            // The name that most pages of the site carry: "Université Laval" before "FSA ULaval"
            var often: [String: Int] = [:]
            for name in names { often[name, default: 0] += 1 }
            var top: (name: String, rank: (Double, Int, Int, String))?
            for (name, times) in often {
                let spells = cover(label, name)
                guard spells >= enough else { continue }
                let rank: (Double, Int, Int, String) = ((spells * 10).rounded(), times, -name.count, name)
                if let known = top, rank < known.rank { continue }
                top = (name, rank)
            }
            guard let name = top?.name else { return nil }
            return name.count > 44 ? spelled(label, name) : name
        }
        // What an article is about is not the name of the site: "Korean Fashion" at fashionvise.com/korean-fashion-trends
        func subject(_ name: String, _ page: Page) -> Bool { cover(label, name) < 0.75 && telling(name).isSubset(of: Set(words(page.path))) }
        return best(pages.flatMap { p in names(in: p.title).filter { !subject($0, p) } }, enough) ?? best(titles, 0.75) ?? best(pages.flatMap { headings($0.text) }, enough)
    }

    /// "maple.example.qc.ca" -> "example.qc.ca"
    static func site(_ host: String) -> String {
        let p = host.split(separator: "."), n = p.count
        guard n > 2 else { return host }
        let short = p[n - 1].count == 2 && (p[n - 2].count == 2 || ["com", "gov", "org", "net", "gouv", "edu", "ac"].contains(p[n - 2]))
        return p.suffix(short ? 3 : 2).joined(separator: ".")
    }

    /// The parts of a page's title that may be a name: "Contact us | Example Ltd." -> "Example Ltd."
    static func names(in title: String) -> [String] {
        title.replacingOccurrences(of: #"^\[PDF\]\s*|\s+[|\-–—·•»›:]+(\s+|$)|\s*[|»]\s*|:\s+|\s\(@.*$|\s+https?://.*$"#, with: "\u{1}", options: .regularExpression)
            .split(separator: "\u{1}").map { unheaded($0.trimmingCharacters(in: CharacterSet(charactersIn: " -–—|·,.\t"))) }.filter { $0.count > 1 && !generic($0) }
    }
    /// "Contact Data Sciences" -> "Data Sciences"
    private static func unheaded(_ part: String) -> String {
        part.replacingOccurrences(of: #"(?i)^(contact(ez)?|about|welcome to|bienvenue (à|chez)|find)( us)?\s+(?=\S)|\.? (company )?(information|overview|profile)$"#, with: "", options: .regularExpression)
    }

    /// Headings, lines in bold print, links, and names in the page's own machine-readable part.
    private static func headings(_ text: String) -> [String] {
        text.split(whereSeparator: \.isNewline).compactMap { line in heading(line) ?? line.range(of: #"(?<="name": ")[^"]{2,60}(?=")"#, options: .regularExpression).map { String(line[$0]) } }.filter { !generic($0) }
    }
    private static func heading(_ line: Substring) -> String? {
        let l = line.trimmingCharacters(in: CharacterSet(charactersIn: " *-+|\t"))
        guard l.hasPrefix("#") || line.contains("**") && l.count < 90 || l.hasPrefix("[") && l.count < 200 else { return nil }
        let t = bare(l)
        return fits(t) ? t : nil
    }
    /// Short enough for a name, with letters, and neither a sentence nor an address.
    private static func fits(_ t: String) -> Bool {
        guard t.count > 1, t.count < 70, let first = t.unicodeScalars.first, t.rangeOfCharacter(from: .letters) != nil, !t.contains("@"), !t.contains("?"), !t.contains("://"), t.split(separator: " ").count <= 9 else { return false }
        if t.range(of: #",\s*[A-Z]{2}\.?$|\b[A-Z]\d[A-Z]\s?\d[A-Z]\d\b|\b[A-Z]{2} \d{5}\b"#, options: .regularExpression) != nil { return false }      // "Merritt, BC V1K 1G2"
        let firm = t.range(of: #"(?i)\b(inc|ltd|ltée|ltee|llc|enr|corp|co)\b\.?$"#, options: .regularExpression) != nil
        return firm || !t.hasSuffix(".") && t.filter(\.isNumber).count < 3 && !CharacterSet.lowercaseLetters.contains(first)
    }

    private static func nameAbove(_ above: String, _ title: String) -> String? {
        func good(_ t: String) -> Bool { fits(t) && !generic(t) && !category(t) }
        let lines = above.split(omittingEmptySubsequences: false, whereSeparator: \.isNewline)
        if let row = lines.last, !row.isEmpty {
            if row.contains("|"), let cell = row.split(separator: "|").map({ bare(String($0)) }).first(where: good) { return cell }
            // "Super Save Disposal Phone: 403-555-0100"
            let lead = bare(String(row)).replacingOccurrences(of: #"(?i)[\s:,–-]*(phone|ph|tel|telephone|téléphone|call|fax|toll[- ]free)?[\s.:,(+–-]*$"#, with: "", options: .regularExpression)
            let same = unheaded(lead)
            if good(same), same.split(separator: " ").count <= 6 { return same }
        }
        for line in lines.dropLast().reversed() {
            if let h = heading(line) { if good(h) { return h }; continue }
            // A plain line that is only a name: "United Furniture Warehouse"
            let t = bare(String(line))
            if good(t), t.split(separator: " ").count <= 6, t.split(separator: " ").count > 1, t.split(separator: " ").allSatisfy({ $0.first!.isUppercase || $0.count < 4 || !$0.first!.isLetter }), !title.contains(t) { return t }
        }
        return nil
    }

    /// "Birks" and "Maison Birks": every word that says something stands in the longer name too.
    private static func same(_ a: String, _ b: String) -> Bool {
        let x = telling(a), y = telling(b), few = x.count <= y.count ? x : y
        return !few.isEmpty && few.isSubset(of: x.count <= y.count ? y : x) && few.contains { $0.count > 2 }
    }
    /// The words that tell this name from others. All of them when none does: "Canada.ca"
    static func telling(_ name: String) -> Set<String> {
        let all = Set(words(name)), few = all.filter { $0.count > 1 && !empty.contains($0) && !["inc", "ltd", "llc", "ltee", "corp", "co", "com", "ca", "org", "net"].contains($0) }
        return few.isEmpty ? all : few
    }
    private static func stands(_ name: String, in text: String) -> Bool { words(text).joined(separator: " ").contains(words(name).joined(separator: " ")) }
    /// The title of a list, not of a business: "Roofing contractors in Magog"
    private static func category(_ t: String) -> Bool {
        t.range(of: #"(?i)\b(contractors|companies|entrepreneurs|stores|dealers|providers|entreprises en|services in|near me|près de|best|top \d+|find a|list of|results|report|rapport|procès-verbal|numbers for|directory)\b"#, options: .regularExpression) != nil
    }

    // MARK: Letters

    /// Without the marks of the page's markup.
    private static func bare(_ text: String) -> String {
        text.replacingOccurrences(of: #"!?\[([^\]]*)\]\([^)]*\)"#, with: "$1", options: .regularExpression)
            .replacingOccurrences(of: #"[#*_\\\[\]^]+|<[^>]*>"#, with: "", options: .regularExpression).trimmingCharacters(in: CharacterSet(charactersIn: " |:–-•·,>+\t"))
    }
    private static func plain(_ text: String) -> String {
        String(String.UnicodeScalarView(text.unicodeScalars.filter { !(0x200B...0x200F).contains($0.value) && $0.value != 0xFEFF && $0.value != 0xAD })).replacingOccurrences(of: "&amp;", with: "&").replacingOccurrences(of: "&#39;", with: "'")
    }
    private static func fold(_ text: String) -> String { text.folding(options: [.diacriticInsensitive, .caseInsensitive], locale: Locale(identifier: "en")).lowercased() }
    static func words(_ text: String) -> [String] { fold(text).split { !$0.isLetterOrDigit }.map(String.init) }

    /// How much of a web address the beginnings of these words spell out, in order: "uvic" is all of "University of Victoria".
    static func cover(_ label: String, _ name: String) -> Double {
        let l = Array(fold(label)), w = words(name).map(Array.init)
        guard !l.isEmpty, !w.isEmpty, !name.contains("@") else { return 0 }
        var best = [Double](repeating: 0, count: l.count + 1)
        for word in w {
            var next = best
            for i in 0..<l.count {
                next[i + 1] = max(next[i + 1], next[i])
                var k = 0
                while k < word.count, i + k < l.count, word[k] == l[i + k] { k += 1; next[i + k] = max(next[i + k], best[i] + (k == 1 && word.count > 2 ? 0.8 : Double(k))) }
            }
            best = next
        }
        return best[l.count] / Double(l.count)
    }
    /// Out of a long title only the words that spell the web address.
    private static func spelled(_ label: String, _ title: String) -> String {
        let w = title.split(separator: " "), full = cover(label, title)
        for n in 1...w.count { for i in 0...(w.count - n) { let t = w[i..<(i + n)].joined(separator: " "); if cover(label, t) >= full - 0.001 { return t } } }
        return title
    }

    /// Words that head a page or a paragraph and name nobody.
    private static func generic(_ text: String) -> Bool {
        let w = words(text)
        return w.isEmpty || text.rangeOfCharacter(from: .letters) == nil || w.allSatisfy { empty.contains($0) || $0.count < 2 || Int($0) != nil } || place(text)
    }
    /// A state or a province, alone or after a town: "Illinois", "Seymour, Illinois"
    private static func place(_ text: String) -> Bool {
        let parts = text.split(separator: ",").map { words(String($0)).joined(separator: " ") }.filter { !$0.isEmpty && !["usa", "us", "united states", "canada"].contains($0) }
        return parts.isEmpty || parts.count < 4 && regions.contains(parts.last!)
    }
    /// A list written as text: its parts, without the spaces around them.
    private static func parted(_ list: String, at mark: Character) -> Set<String> {
        var parts: Set<String> = []
        for part in list.split(whereSeparator: { (c: Character) -> Bool in c == mark || c == "\n" }) {
            let word = String(part).trimmingCharacters(in: .whitespaces)
            if !word.isEmpty { parts.insert(word) }
        }
        return parts
    }
    private static let empty: Set<String> = parted(fold("""
        home accueil contact contacts contactez contacter nous joindre about propos us our notre nos votre your you welcome bienvenue page pages phone phones telephone tel number numbers numero call text sms fax email mail courriel
        address adresse adresses hours heures location locations map carte web website site online services service info information informations overview headquarters details more view visit menu search recherche find the and for with les des une a an of to in on at or
        la le de du et en au office offices bureau bureaux central main general inquiries inquiry support help aide faq login news events blog careers jobs privacy policy terms conditions copyright all rights reserved footer header navigation links quick follow social media
        directory directories profile business businesses company companies reviews review rating score description products gallery photos team staff people department departments mailing primary practice provider name names status active back top results result listing listings
        get touch send message form request quote free appointment book today now open closed monday tuesday wednesday thursday friday saturday sunday lundi mardi mercredi jeudi vendredi samedi dimanche facebook twitter instagram linkedin youtube show less other
        under construction coming soon toll cell mobile direct prices price warehouse outbound sales hotline ext extension customer client clients care option options where when who what how why days week by per see canada ontario quebec alberta manitoba toronto montreal vancouver calgary edmonton ottawa laval north south east west northern southern eastern western central island region zone district inquiry inquiries enquiry enquiries registration registrations registrar arrangement arrangements payment payments assessment individual individuals employer employers overpayment non emergency
        """), at: " ")

    private static let regions: Set<String> = parted("""
        alabama,alaska,arizona,arkansas,california,colorado,connecticut,delaware,district of columbia,florida,georgia,hawaii,idaho,illinois,indiana,iowa,kansas,kentucky,louisiana,maine,maryland,massachusetts,michigan,minnesota,mississippi,missouri,montana
        nebraska,nevada,new hampshire,new jersey,new mexico,new york,north carolina,north dakota,ohio,oklahoma,oregon,pennsylvania,puerto rico,rhode island,south carolina,south dakota,tennessee,texas,utah,vermont,virginia,washington,west virginia,wisconsin,wyoming
        british columbia,colombie britannique,alberta,saskatchewan,manitoba,ontario,quebec,new brunswick,nouveau brunswick,nova scotia,nouvelle ecosse,prince edward island,newfoundland and labrador,newfoundland,yukon,northwest territories,nunavut
        """, at: ",")

    private static let directories: Set<String> = parted("""
        yellowpages.ca pagesjaunes.ca yellowpages.com bbb.org zoominfo.com yelp.com yelp.ca facebook.com linkedin.com instagram.com opengovca.com opencorporates.com dnb.com mapquest.com chamberofcommerce.com construction411.com
        trouverunentrepreneur.com veriflicence.ca plombiersqc.ca annuaireplombiers.ca cshq.ca laconstruction.ca gaf.ca gaf.com portailconstructo.com construmd.com affairespublications.com kijiji.ca centris.ca realtor.ca npidb.org npiprofile.com
        fresha.com agencycanada.com medicare.gov tebra.com healthgrades.com webmd.com ratemds.com medicard.com cpsa.ca allbiz.com cylex.ca hotfrog.ca n49.com canpages.ca foursquare.com tripadvisor.ca tripadvisor.com
        indeed.com glassdoor.com crunchbase.com rocketreach.co signalhire.com pissedconsumer.com trustpilot.com mergr.com tradesverified.ca buildzoom.com houzz.com homestars.com thumbtack.com angi.com findhelp.org 211qc.ca
        """, at: " ")

    /// Offices whose numbers other people put on their own sites.
    private static let office = #"(?i)\b(canada revenue|revenue (agency|canada)|revenu (du )?(canada|québec|quebec)|agence du revenu|service canada|government of|gouvernement|ministry of|minist[eè]re|border services|police (department|service|station)|service de police|cra|irs|rcmp|grc)\b"#

    /// Whose pages these are on canada.ca, in English and in French.
    private static let departments: [String: String] = [
        "revenue-agency": "Canada Revenue Agency", "agence-revenu": "Canada Revenue Agency",
        "immigration-refugees-citizenship": "Immigration Canada (IRCC)", "immigration-refugies-citoyennete": "Immigration Canada (IRCC)",
        "employment-social-development": "Service Canada", "emploi-developpement-social": "Service Canada",
        "public-health": "Public Health Agency of Canada", "sante-publique": "Public Health Agency of Canada",
        "health-canada": "Health Canada", "sante-canada": "Health Canada",
    ]
    /// One business per page, and its name opens the title.
    private static let profiles: Set<String> = ["facebook.com", "instagram.com", "linkedin.com", "zoominfo.com", "bbb.org", "rocketreach.co", "npidb.org", "dnb.com", "crunchbase.com", "npiprofile.com"]

    /// How many different phone numbers a page prints.
    private static func phones(_ text: String) -> Int {
        guard let rule = try? NSRegularExpression(pattern: #"(?<![0-9])\(?([2-9][0-9]{2})\)?[\s.\-]{0,3}([2-9][0-9]{2})[\s.\-]{0,3}([0-9]{4})(?![0-9])"#) else { return 0 }
        return Set(rule.matches(in: text, range: NSRange(text.startIndex..., in: text)).map { m in (1...3).map { String(text[Range(m.range(at: $0), in: text)!]) }.joined() }).count
    }

    /// Fit for the card: no shouting, no endless names.
    static func tidy(_ name: String) -> String {
        var n = bare(name).replacingOccurrences(of: #"[®™©]|(?<=[a-z])TM\b|\s*;.*$"#, with: "", options: .regularExpression)
        if let r = n.range(of: #"\s*[,(]\s?.*$"#, options: .regularExpression), n.distance(from: n.startIndex, to: r.lowerBound) > 9, n[r].range(of: #"(?i)^\s*,\s*(inc|ltd|llc|ltée)"#, options: .regularExpression) == nil { n = String(n[..<r.lowerBound]) }
        let letters = n.filter(\.isLetter)
        if letters.count > 6, letters == letters.uppercased(), n.contains(" ") {
            n = n.split(separator: " ").map { $0.count < 4 && !["AND", "THE", "OF", "DE", "DES", "DU", "LA", "LES", "ET", "FOR", "INC", "LTD"].contains(String($0)) ? String($0) : $0.prefix(1) + $0.dropFirst().lowercased() }.joined(separator: " ")
        }
        guard n.count > 44 else { return n }
        let cut = n.prefix(43)
        return (cut.lastIndex(of: " ").map { String(cut[..<$0]) } ?? String(cut)).trimmingCharacters(in: CharacterSet(charactersIn: " ,-–&")) + "…"
    }
}

private extension Character {
    var isLetterOrDigit: Bool { isLetter || isNumber }
}
