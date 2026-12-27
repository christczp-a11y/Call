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
    /// A site that lists the number as reported.
    var reported: String?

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
        let printed = pages.compactMap { p in place(of: digits, in: p).map { (page: p, at: $0) } }, real = printed.filter { !aboutNumbers($0.page) && !classified($0.page) }
        trace.reported = printed.first { aboutNumbers($0.page) && reports($0.page, $0.at) }?.page.host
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

    /// Where all ten digits stand together, written as phone numbers are written.
    private static func place(of d: String, in page: Page) -> Range<String.Index>? {
        let a = d.prefix(3), b = d.dropFirst(3).prefix(3), c = d.suffix(4), gap = #"[\s.\-\u2010-\u2015\\/]*"#, rule = "(?<![0-9])(?:\\+?1\(gap))?\\(?\(a)\\)?\(gap)\(b)\(gap)\(c)(?![0-9])"
        if let r = page.text.range(of: rule, options: .regularExpression) { return r }
        return page.title.range(of: rule, options: .regularExpression) == nil ? nil : page.text.startIndex..<page.text.startIndex
    }

    /// Pages that collect numbers: complaint lists, area codes, look-up services, directories of people. They name no owner, or a private person.
    private static func aboutNumbers(_ page: Page) -> Bool {
        page.title.range(of: #"(?i)area code \d{3}|\b\d{3} area code|reverse (phone|lookup)|phone (number )?lookup|caller id|who call(s|ed)|reported numbers|spam call|(stop|block) calls|calls? from \(?\d{3}|(?<!\d)\d{3}-\d{3}(?!-?\d)"#, options: .regularExpression) != nil
            || !directories.contains(site(page.host)) && page.host.range(of: "caller|callfilter|callingyou|phone|800notes|lookup|whocall|spam|scam|robokiller|trustornah|canadial|fullreveal|tellows|shouldianswer|whitepages|peoplesearch|411\\.|spokeo|radaris|beenverified|anywho|thatsthem|canadapages|clustrmaps", options: .regularExpression) != nil
    }
    /// The number stands in the list with how often it was reported.
    private static func reports(_ page: Page, _ at: Range<String.Index>) -> Bool {
        page.text[at.lowerBound...].prefix(130).range(of: #"(?i)(?<![0-9-])[1-9]\d{0,3} (complaint|report)s?\b"#, options: .regularExpression) != nil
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
        if profiles.contains(host), let first = parts.first, !category(first) { return [(first, false, 2.4)] }
        var out: [(String, Bool, Double)] = []
        let listing = directories.contains(host) || (page.host + page.path).range(of: #"annuaire|director|yellow|registry|npi|opengov|member|membre|commerce|/biz|/bus/|compan|firm|profile|organi[sz]ation|provider|entrepreneur|contractor|broker|courtier|repertoire|bottin|/stores?/"#, options: .regularExpression) != nil
        let theirs = page.path.split(separator: "/").count <= 1 || (page.path + " " + page.title).range(of: "(?i)contact|about|propos|joindre|location|privacy|terms", options: .regularExpression) != nil || page.text.range(of: "@" + host, options: .caseInsensitive) != nil
        // The owner's own site: its name spells the web address, and the page is one where people put their own number.
        if let brand, theirs || again, !listing, others <= 12 { out.append((brand, true, theirs ? (others <= 4 ? 3 : 2.7) : 2.4)) }
        // A page about one business on another site: its title names the business, and the name comes again above the number.
        let titled = page.title.filter(\.isNumber).contains(digits)
        if let subject = parts.first(where: { $0 != brand && fits($0) && !category($0) && (titled || stands($0, in: above)) }) { out.append((subject, false, titled || listing || brand == nil ? 2.6 : 1.5)) }
        // A list: the name in the same row or line, or the closest one above.
        if let near = nameAbove(above, page.title), near != brand { out.append((near, false, listing ? 2 : 1.6)) }
        if brand == nil, theirs, !listing, others <= 4 { out.append((page.host, true, 1.2)) }
        return out
    }

    /// The name of a site: out of the titles of its pages, what others call it, or its headings, whatever spells its web address best.
    private static func brand(_ site: String, _ titles: [String], _ pages: [Page]) -> String? {
        let label = String(site.prefix { $0 != "." }.filter(\.isLetterOrDigit)), enough = label.count <= 5 ? 0.75 : 0.5
        func best(_ names: [String], _ enough: Double) -> String? {
            names.map { ($0, cover(label, $0)) }.filter { $0.1 >= enough }.max { ($0.1, -$0.0.count) < ($1.1, -$1.0.count) }.map { $0.0.count > 44 ? spelled(label, $0.0) : $0.0 }
        }
        return best(pages.flatMap { names(in: $0.title) }, enough) ?? best(titles, 0.75) ?? best(pages.flatMap { headings($0.text) }, enough)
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
    private static func words(_ text: String) -> [String] { fold(text).split { !$0.isLetterOrDigit }.map(String.init) }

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
        return w.isEmpty || text.rangeOfCharacter(from: .letters) == nil || w.allSatisfy { empty.contains($0) || $0.count < 2 || Int($0) != nil }
    }
    private static let empty = Set(fold("""
        home accueil contact contacts contactez contacter nous joindre about propos us our notre nos votre your you welcome bienvenue page pages phone phones telephone tel number numbers numero call text sms fax email mail courriel
        address adresse adresses hours heures location locations map carte web website site online services service info information informations overview headquarters details more view visit menu search recherche find the and for with les des une a an of to in on at or
        la le de du et en au office offices bureau bureaux central main general inquiries inquiry support help aide faq login news events blog careers jobs privacy policy terms conditions copyright all rights reserved footer header navigation links quick follow social media
        directory directories profile business businesses company companies reviews review rating score description products gallery photos team staff people department departments mailing primary practice provider name names status active back top results result listing listings
        get touch send message form request quote free appointment book today now open closed monday tuesday wednesday thursday friday saturday sunday lundi mardi mercredi jeudi vendredi samedi dimanche facebook twitter instagram linkedin youtube show less other
        under construction coming soon toll cell mobile direct prices price warehouse outbound sales hotline ext extension customer client clients care option options where when who what how why days week by per see canada ontario quebec alberta manitoba toronto montreal vancouver calgary edmonton ottawa laval
        """).split { $0 == " " || $0 == "\n" }.map(String.init))

    private static let directories = Set("""
        yellowpages.ca pagesjaunes.ca yellowpages.com bbb.org zoominfo.com yelp.com yelp.ca facebook.com linkedin.com instagram.com opengovca.com opencorporates.com dnb.com mapquest.com chamberofcommerce.com construction411.com
        trouverunentrepreneur.com veriflicence.ca plombiersqc.ca annuaireplombiers.ca cshq.ca laconstruction.ca gaf.ca gaf.com portailconstructo.com construmd.com affairespublications.com kijiji.ca centris.ca realtor.ca npidb.org npiprofile.com
        fresha.com agencycanada.com medicare.gov tebra.com healthgrades.com webmd.com ratemds.com medicard.com cpsa.ca allbiz.com cylex.ca hotfrog.ca n49.com canpages.ca foursquare.com tripadvisor.ca tripadvisor.com
        indeed.com glassdoor.com crunchbase.com rocketreach.co signalhire.com pissedconsumer.com trustpilot.com mergr.com tradesverified.ca buildzoom.com houzz.com homestars.com thumbtack.com angi.com findhelp.org 211qc.ca
        """.split { $0 == " " || $0 == "\n" }.map(String.init))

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
