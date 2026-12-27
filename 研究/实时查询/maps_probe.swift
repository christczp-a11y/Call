// Does Apple's map know who a phone number belongs to? Asks by number only and times the answer.
// Apple's terms allow no storing of what the map returns, so names are compared here in memory and only yes/no and milliseconds are written down.
// Runs on a Mac: swiftc -O -parse-as-library maps_probe.swift -o probe && ./probe list.tsv      (list: group <tab> 10-digit number <tab> known name or website)
import Foundation
import MapKit

func digits(_ s: String?) -> String { let d = (s ?? "").filter { $0.isASCII && $0.isNumber }; return d.count == 11 && d.first == "1" ? String(d.dropFirst()) : d }
func pretty(_ n: String, _ style: Int) -> String {
    let a = n.prefix(3), b = n.dropFirst(3).prefix(3), c = n.suffix(4)
    return style == 0 ? "+1\(n)" : style == 1 ? "(\(a)) \(b)-\(c)" : "\(a)-\(b)-\(c)"
}
let canada = MKCoordinateRegion(center: .init(latitude: 52, longitude: -96), span: .init(latitudeDelta: 30, longitudeDelta: 80))

/// Words of four letters or more, without accents.
func words(_ s: String) -> [String] { s.folding(options: [.diacriticInsensitive, .caseInsensitive], locale: nil).split { !$0.isLetter && !$0.isNumber }.map(String.init).filter { $0.count > 3 } }
/// The names agree when they share a word, or when a word of one is part of the other's web address.
func agree(_ found: String, _ known: String) -> Bool {
    let a = words(found), b = Set(words(known)), flat = known.lowercased().filter { $0.isLetter || $0.isNumber }
    return a.contains { b.contains($0) || flat.contains($0) }
}

struct Answer { var hit = false, agrees = false, other = 0, seconds = 0.0, error = "" }
@MainActor func ask(_ n: String, known: String, style: Int, region: MKCoordinateRegion?) async -> Answer {
    let request = MKLocalSearch.Request()
    request.naturalLanguageQuery = pretty(n, style)
    if let region { request.region = region }
    let clock = ContinuousClock.now
    var a = Answer()
    do {
        let found = try await MKLocalSearch(request: request).start()
        if let hit = found.mapItems.first(where: { digits($0.phoneNumber) == n }) { a.hit = true; a.agrees = !known.isEmpty && agree((hit.name ?? "") + " " + (hit.url?.host() ?? ""), known) }
        a.other = found.mapItems.count
    } catch { a.error = "\((error as NSError).domain) \((error as NSError).code)" }
    a.seconds = (ContinuousClock.now - clock) / .seconds(1)
    return a
}

@main struct Probe {
    @MainActor static func main() async throws {
        setvbuf(stdout, nil, _IOLBF, 0)
        let list = try String(contentsOfFile: CommandLine.arguments[1], encoding: .utf8).split(separator: "\n").map { $0.split(separator: "\t", omittingEmptySubsequences: false).map(String.init) }.filter { $0.count >= 2 && $0[1].count == 10 }
        // Which way of writing the number works best, on numbers that are on another map.
        let known = list.filter { $0[0] == "map" }.prefix(8)
        var best = (0, -1, "none")
        for style in 0..<3 {
            for (name, region) in [("none", nil), ("canada", canada)] as [(String, MKCoordinateRegion?)] {
                var hits = 0, secs: [Double] = [], errors: [String] = []
                for row in known { let a = await ask(row[1], known: "", style: style, region: region); if a.hit { hits += 1 }; secs.append(a.seconds); if !a.error.isEmpty { errors.append(a.error) }; try await Task.sleep(for: .seconds(1.25)) }
                print("FORMAT", style, name, "hits", hits, "of", known.count, "median", String(format: "%.2f", secs.sorted()[secs.count / 2]), "errors", Dictionary(grouping: errors) { $0 }.mapValues(\.count))
                if hits > best.1 { best = (style, hits, name) }
            }
        }
        print("BEST", best)
        var tally: [String: (n: Int, hit: Int, agree: Int, secs: [Double], err: Int)] = [:]
        for row in list {
            let region = best.2 == "none" ? nil : canada, name = row.count > 2 ? row[2] : ""
            var a = await ask(row[1], known: name, style: best.0, region: region)
            if !a.error.isEmpty, a.error != "MKErrorDomain 4" { try await Task.sleep(for: .seconds(20)); a = await ask(row[1], known: name, style: best.0, region: region) }
            var t = tally[row[0]] ?? (0, 0, 0, [], 0)
            t.n += 1; t.secs.append(a.seconds); if a.hit { t.hit += 1 }; if a.agrees { t.agree += 1 }; if !a.error.isEmpty, a.error != "MKErrorDomain 4" { t.err += 1 }
            tally[row[0]] = t
            print("ROW", row[0], row[1], a.hit ? "yes" : "no", a.agrees ? "agrees" : "-", a.other, String(format: "%.2f", a.seconds), a.error)
            try await Task.sleep(for: .seconds(1.25))
        }
        for (g, t) in tally.sorted(by: { $0.key < $1.key }) { let s = t.secs.sorted(); print("GROUP", g, "asked", t.n, "owner found", t.hit, "name agrees", t.agree, "errors", t.err, "median", String(format: "%.2f", s[s.count / 2]), "nine in ten under", String(format: "%.2f", s[min(s.count - 1, s.count * 9 / 10)]), "slowest", String(format: "%.2f", s.last!)) }
    }
}
