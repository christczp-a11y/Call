import Foundation

/// The calls this phone has announced to the app. The list never leaves the phone.
struct CallLog: Codable, Equatable {
    struct Ring: Codable, Equatable, Identifiable {
        var id: Date { at }
        /// Nil when the phone showed a name: names are not kept.
        let key: String?
        /// The number as the phone wrote it, with a label of the phone company if there was one.
        let text: String
        let at: Date
        /// Seconds from the notice to the finished card, the look on the web included.
        var took: Double?
        /// How the look on the web went, if there was one. The name it brought is not kept.
        var look: Look?
        /// The phone has reported this call as missed. The next notice with the same number is another call.
        var over: Bool?
        /// Where the card went on an unlocked phone. Nil on a locked one.
        var way: Way?
        /// Whether the phone was still ringing when the system let the action run.
        var live: Bool?
        /// What the card came to. Nil when it only repeated what the owner of the phone had said before.
        var said: NumberFacts.Card.Said?
    }
    enum Way: Codable, Equatable {
        /// On the app's own page, so many seconds after the notice.
        case page(Double)
        /// Into the system's card, because the app could not come to the front.
        case card(String)
    }
    enum Look: String, Codable { case found, nothing, failed }
    private(set) var rings: [Ring] = []

    private static let file = URL.applicationSupportDirectory.appending(path: "calls.json")
    static func load() -> CallLog { (try? JSONDecoder().decode(CallLog.self, from: Data(contentsOf: file))) ?? CallLog() }
    func save() {
        try? FileManager.default.createDirectory(at: .applicationSupportDirectory, withIntermediateDirectories: true)
        try? JSONEncoder().encode(self).write(to: Self.file, options: [.atomic, .completeFileProtectionUntilFirstUserAuthentication])
    }

    /// One call can bring several notices: while it rings, when it was missed, when a voicemail is left. They all belong to one entry.
    /// A notice of a missed call often has no number at all; it then belongs to the call that rang a moment ago.
    /// Returns the entry the notice belongs to.
    mutating func note(_ reading: Caller.Reading, _ text: String, at now: Date) -> Ring {
        let key = reading.caller.key
        if reading.missed {
            let i = key == nil ? rings.indices.last : rings.lastIndex { $0.key == key }
            if let i, now.timeIntervalSince(rings[i].at) < 600 { rings[i].over = true; return rings[i] }
        } else if let last = rings.last, last.key == key, last.over != true, now.timeIntervalSince(last.at) < 45 { return last }
        let ring = Ring(key: key, text: key == nil ? "" : text, at: now, over: reading.missed ? true : nil)
        rings.append(ring)
        if rings.count > 500 { rings.removeFirst(rings.count - 500) }
        return ring
    }

    mutating func took(_ seconds: Double, _ ring: Ring, _ look: Look? = nil, _ said: NumberFacts.Card.Said? = nil) {
        if let i = rings.lastIndex(where: { $0.at == ring.at }) { rings[i].took = seconds; rings[i].look = look; rings[i].said = said }
    }

    /// Keeps what became of the card of the last call.
    static func noteLast(_ change: (inout Ring) -> Void) {
        var log = load()
        guard let i = log.rings.indices.last else { return }
        change(&log.rings[i])
        log.save()
    }

    /// How many times this caller has rung up to and including this call, and how many of those on the same day.
    func count(_ ring: Ring) -> (calls: Int, today: Int) {
        guard let key = ring.key else { return (1, 1) }
        let same = rings.filter { $0.key == key && $0.at <= ring.at }
        return (max(same.count, 1), max(same.filter { Calendar.current.isDate($0.at, inSameDayAs: ring.at) }.count, 1))
    }

    /// How many other numbers with the same first seven digits have rung here in the past year. A campaign often walks through one block.
    func neighbours(_ ring: Ring) -> Int {
        guard let key = ring.key, key.hasPrefix("+1"), key.count == 12 else { return 0 }
        return Set(rings.filter { $0.at <= ring.at && ring.at.timeIntervalSince($0.at) < 365 * 86400 }.compactMap(\.key).filter { $0 != key && $0.hasPrefix(key.prefix(9)) }).count
    }

    mutating func clear() { rings = [] }
}

extension NumberFacts.Online {
    var look: CallLog.Look {
        switch self {
        case .web(let trace): return trace.sites > 0 ? .found : .nothing
        case .map: return .found
        case .failed, .asking: return .failed
        }
    }
}
