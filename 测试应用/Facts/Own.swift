import Foundation

/// What only this phone knows about numbers: the ones its owner has saved, and what the owner said about earlier calls. Neither ever leaves the phone.

/// Offices, hospitals and schools get their numbers by the hundred. So a stranger whose number stands next to a saved one may well ring from the same place.
struct Saved: Codable, Equatable {
    struct Near: Equatable {
        let name: String
        /// Less than a hundred numbers away. Otherwise among the same thousand.
        let close: Bool
    }
    /// Ten digits, and the name they are saved under.
    let names: [String: String]

    /// The saved number that stands nearest, among the same thousand. Nil for a saved number itself: for that the phone shows the name.
    func near(_ digits: String) -> Near? {
        guard digits.count == 10, let n = Int(digits), names[digits] == nil else { return nil }
        let block = digits.prefix(7), all = names.filter { $0.key.hasPrefix(block) }.map { (away: abs(Int($0.key)! - n), name: $0.value) }
        return all.min { ($0.away, $0.name) < ($1.away, $1.name) }.map { Near(name: $0.name, close: $0.away < 100) }
    }
}

/// What the owner of the phone said about a caller.
enum Mark: String, Codable { case normal, spam }

extension NumberFacts.Card {
    /// What a card came to, in one word. Kept with the call, so that the app can count later how often it was wrong. No name is kept.
    enum Said: String, Codable { case spam, careful, name, other }
    var said: Said { accused ? .spam : careful ? .careful : named ? .name : .other }

    /// The owner's own word goes before everything we work out. A number called normal is never called spam again.
    func marked(_ mark: Mark, _ english: Bool) -> NumberFacts.Card {
        if mark == .normal, named { return self }
        let spam = mark == .spam, line = spam ? (english ? "You marked it as spam" : "你标过：骚扰") : (english ? "You marked it as normal" : "你标过：正常")
        let parts = spam ? [NumberFacts.Part(name: english ? "Spam" : "骚扰推销", tenths: 9, kind: .spam)] : []
        // What complained numbers do when somebody picks up does not go with a caller known to be normal.
        let rows = spam ? rows : rows.filter { !["If you pick up", "接起来多半是"].contains($0.label) }
        return NumberFacts.Card(headline: line, note: spam && named ? headline : "", number: number, parts: parts, rows: rows, spam: self.spam, centre: centre, shop: shop, person: person, showsParts: spam, named: named, accused: spam, marked: true)
    }
}
