import Foundation

/// What the text of a notification from the Phone app says about the caller.
enum Caller: Equatable {
    case number(String)     // ten digits, North America
    case abroad(String)     // "+86 138 0013 8000"
    case odd(String)        // digits, but not as many as a phone number has
    case hidden             // the caller switched the number off
    case missing            // the network passed no number on
    case name(String)       // somebody in the contacts, or a name sent by the phone company

    struct Reading: Equatable {
        let caller: Caller
        /// "Likely Spam" and the like, put there by the phone company.
        var label: String? = nil
        /// The notice came after the ringing: a missed call or a voicemail.
        var missed = false
        /// The phone rings right now, and it is nobody from the contacts.
        var rings: Bool { !missed && caller.key != nil }
    }

    /// The wording on iOS 27 has been seen for ordinary numbers and for missed calls; the hidden and unknown ones still have to be seen on a real phone.
    private static let hiddenWords: Set<String> = ["no caller id", "private", "private number", "private caller", "blocked", "blocked number", "restricted", "restricted number", "anonymous", "withheld", "withheld number", "无主叫号码", "无来电显示", "隐藏号码", "私人号码"]
    private static let missingWords: Set<String> = ["unknown", "unknown caller", "unknown number", "unavailable", "not available", "未知", "未知来电", "未知号码"]

    /// What some phone companies write instead of "spam" (rogers.com: "Political", "Non-profit", "Survey"; att.com: telemarketers, political, account services, nonprofits, surveys). Only as a line of its own next to a number: "Charity" is also a first name.
    static let sorts: [String: (zh: String, en: String)] = {
        let kinds: [([String], (String, String))] = [
            (["telemarketer", "telemarketers", "telemarketing", "telemarketing call"], ("电话推销", "telemarketer")), (["debt collector", "debt collection", "collections"], ("催收", "debt collector")),
            (["survey", "surveys", "survey call"], ("调查", "survey")), (["political", "political call"], ("政治宣传", "political call")),
            (["nonprofit", "nonprofits", "nonprofit call", "non-profit", "non-profits", "charity"], ("慈善机构", "non-profit")), (["account services"], ("账户服务", "account services"))]
        var all: [String: (zh: String, en: String)] = [:]
        for (words, name) in kinds { for w in words { all[w] = (name.0, name.1) } }
        return all
    }()

    static func read(_ text: String) -> Reading {
        // "Caller Facts Caller ID: Vancouver General": a name out of our own list or another app's, not a word from the phone company
        let lines = clean(text).split(separator: "\n").map { $0.trimmingCharacters(in: .whitespaces) }.filter { !$0.isEmpty && $0.range(of: "caller id:", options: .caseInsensitive) == nil }, small = lines.map { $0.lowercased() }
        let missed = small.contains { $0.contains("missed") && $0.contains("call") || $0.contains("未接") || $0.contains("voicemail") || $0.contains("语音留言") }
        let label = lines.first { $0.range(of: #"\b(likely|possible|potential|suspected|probable)\s+(spam|fraud|scam)\b|\bscam likely\b|\bspam risk\b"#, options: [.regularExpression, .caseInsensitive]) != nil }
        for l in lines { if let n = number(in: l) { return Reading(caller: n, label: label ?? lines.first { sorts[$0.lowercased()] != nil }, missed: missed) } }
        if small.contains(where: hiddenWords.contains) { return Reading(caller: .hidden, label: label, missed: missed) }
        if small.contains(where: missingWords.contains) { return Reading(caller: .missing, label: label, missed: missed) }
        return Reading(caller: .name(lines.first ?? ""), label: label, missed: missed)
    }

    /// Phones wrap numbers in invisible direction marks and use special spaces, dashes and full-width digits.
    static func clean(_ text: String) -> String {
        var out = ""
        for u in text.unicodeScalars {
            switch u.value {
            case 0x0A, 0x0D, 0x2028, 0x2029: out += "\n"
            case 0x2010...0x2015, 0x2212, 0xFE63, 0xFF0D: out += "-"
            case 0xFF0B: out += "+"
            case 0xFF08: out += "("
            case 0xFF09: out += ")"
            case 0xFF10...0xFF19: out.unicodeScalars.append(Unicode.Scalar(u.value - 0xFF10 + 48)!)
            default:
                if u.properties.generalCategory == .format || u.properties.generalCategory == .control { continue }
                if u.properties.isWhitespace { out += " " } else { out.unicodeScalars.append(u) }
            }
        }
        return out
    }

    private static func number(in line: String) -> Caller? {
        let whole = line.range(of: #"^[0-9+()\-./*# ]+$"#, options: .regularExpression) != nil, digits = line.filter { $0.isASCII && $0.isNumber }
        if whole, digits.count >= 3 { return sort(line, digits) }
        // "(604) 555-0142 mobile": a full number with a word next to it
        guard let r = line.range(of: #"\+?\(?[0-9][0-9()\-. ]{8,}[0-9]"#, options: .regularExpression) else { return nil }
        let part = String(line[r]), d = part.filter { $0.isASCII && $0.isNumber }
        return d.count >= 10 ? sort(part, d) : nil
    }
    private static func sort(_ text: String, _ d: String) -> Caller {
        let t = text.trimmingCharacters(in: .whitespaces)
        if t.hasPrefix("+"), !d.hasPrefix("1") { return d.count >= 5 ? .abroad(t) : .odd(t) }
        if d.count == 10 { return .number(d) }
        if d.count == 11, d.hasPrefix("1") { return .number(String(d.dropFirst())) }
        if d.hasPrefix("011"), d.count >= 11 { return .abroad("+" + d.dropFirst(3)) }        // the North American way to write an international number
        return .odd(t)
    }

    /// The same caller always gets the same key, so the phone can say how often it has rung. Names are not kept.
    var key: String? {
        switch self {
        case .number(let d): return "+1" + d
        case .abroad(let t): return "+" + t.filter { $0.isASCII && $0.isNumber }
        case .odd(let t): return t.filter { $0.isASCII && $0.isNumber }
        case .hidden: return "hidden"
        case .missing: return "missing"
        case .name: return nil
        }
    }
}

extension NumberFacts {
    /// Every ring gets a card. Nil only for a name, because a name is not a number that could be analysed.
    /// `near`: a saved number close by. `mark`: what the owner of the phone said about this caller.
    func card(for reading: Caller.Reading, names: NameList?, world: () -> World?, now: Date = Date(), calls: Int = 1, today: Int = 1, online: Online? = nil, near: Saved.Near? = nil, mark: Mark? = nil) -> Card? {
        guard var card = unmarked(reading, names, world, now, calls, today, online, near) else { return nil }
        if let mark { card = card.marked(mark, english) }
        if card.marked { return card }
        guard let label = reading.label, card.parts.count != 1 else { return card }
        // It names the trade: that goes before what the number alone suggests, not before the owner's name.
        if let sort = Caller.sorts[label.lowercased()] {
            if card.named { return card }
            card.note = (english ? "By the number alone: " : "光看号码：") + card.headline
            card.headline = english ? "Carrier: " + sort.en : "电话公司说是" + sort.zh
            return card
        }
        // The phone company calls it spam and our own card does not say so: the phone company goes first. It sees how many calls leave a number; a phone does not.
        guard !card.accused || !card.note.isEmpty else { return card }
        let fraud = label.range(of: "fraud|scam", options: [.regularExpression, .caseInsensitive]) != nil
        card.careful = true
        // A known owner keeps the first line: phone companies mark honest firms too. Not police, banks and the like: there a marked call is most likely somebody showing their number.
        if card.named, !card.copied {
            card.note = english ? "Carrier: likely \(fraud ? "fraud" : "spam"); maybe not them" : "电话公司标了\(fraud ? "诈骗" : "骚扰")，打来的未必是它"
            return card
        }
        switch reading.caller {
        case .hidden, .missing, .name: card.note = card.headline
        case .number, .abroad, .odd: card.note = (english ? "By the number alone: " : "光看号码：") + card.headline
        }
        card.headline = english ? "Carrier: likely " + (fraud ? "fraud" : "spam") : "电话公司说可能是" + (fraud ? "诈骗" : "骚扰")
        return card
    }

    private func unmarked(_ reading: Caller.Reading, _ names: NameList?, _ world: () -> World?, _ now: Date, _ calls: Int, _ today: Int, _ online: Online?, _ near: Saved.Near?) -> Card? {
        func say(_ zh: String, _ en: String) -> String { english ? en : zh }
        let mark = reading.label.map { Row(label: say("电话公司标记", "Phone company says"), value: $0, times: "") }
        func plain(_ headline: String, _ note: String, _ number: String, _ rows: [(String, String)], blank: String) -> Card {
            Card(headline: headline, note: note, number: number, parts: [], rows: (mark.map { [$0] } ?? []) + rows.map { Row(label: $0.0, value: $0.1, times: "") } + (calls > 1 ? [called(calls, today)] : []), spam: 0, centre: 0, shop: 0, person: 0, showsParts: false, blank: blank)
        }
        switch reading.caller {
        case .number(let d):
            return card(d, listed: names?.entry(for: d), label: mark, calls: calls, today: today, online: online, near: near)
        case .abroad(let text):
            guard let f = world()?.look(text, now: now, english: english) else { return nil }
            return plain(f.headline, f.note, text, f.rows, blank: f.foot)
        case .odd(let text):
            let n = text.filter { $0.isASCII && $0.isNumber }.count
            return plain(say("位数不对的号码", "Wrong number of digits"), say("北美的电话是 10 位", "North American numbers have 10"), text, [(say("这个号码", "This number"), say("\(n) 位", "\(n) digits"))], blank: say("位数不对，没法比较", "Nothing to compare it with"))
        case .hidden:
            return plain(say("对方藏了号码", "Hidden number"), say("是对方自己关掉的", "Blocked by the caller"), "", [(say("会这样打的", "Who calls this way"), say("部分医院和警察局", "Some hospitals and police")), (say("正规推销", "Lawful telemarketers"), say("按规定要显示号码", "Must show a number"))], blank: say("没有号码，不猜", "No number, so no guess"))
        case .missing:
            return plain(say("没收到号码", "No number received"), say("线路没把号码传过来", "The network did not send one"), "", [(say("跟藏号码不同", "Not the same as hidden"), say("不一定是对方故意的", "May not be on purpose"))], blank: say("没有号码，不猜", "No number, so no guess"))
        case .name(let name):
            guard let mark else { return nil }
            return plain(say("通知里没有号码", "No number in the notice"), "", name == mark.value ? "" : name, [], blank: say("没有号码，不猜", "No number, so no guess"))
        }
    }
}
