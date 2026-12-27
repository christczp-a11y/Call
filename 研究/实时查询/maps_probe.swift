// Does Apple's map know who a phone number belongs to? Asks by number only, checks that the answer carries exactly this number, and times it.
// Runs on a Mac: swiftc -O maps_probe.swift -o probe && ./probe list.tsv out.tsv      (list: group <tab> 10-digit number <tab> known name)
import Foundation
import MapKit

func digits(_ s: String?) -> String { let d = (s ?? "").filter { $0.isASCII && $0.isNumber }; return d.count == 11 && d.first == "1" ? String(d.dropFirst()) : d }
func pretty(_ n: String, _ style: Int) -> String {
    let a = n.prefix(3), b = n.dropFirst(3).prefix(3), c = n.suffix(4)
    return style == 0 ? "+1\(n)" : style == 1 ? "(\(a)) \(b)-\(c)" : "\(a)-\(b)-\(c)"
}
let canada = MKCoordinateRegion(center: .init(latitude: 52, longitude: -96), span: .init(latitudeDelta: 30, longitudeDelta: 80))
let vancouver = MKCoordinateRegion(center: .init(latitude: 49.25, longitude: -123.1), span: .init(latitudeDelta: 1, longitudeDelta: 1.5))

struct Answer { var exact: String?, other = 0, seconds = 0.0, error = "" }
@MainActor func ask(_ n: String, style: Int, region: MKCoordinateRegion?) async -> Answer {
    let request = MKLocalSearch.Request()
    request.naturalLanguageQuery = pretty(n, style)
    if let region { request.region = region }
    let clock = ContinuousClock.now
    var a = Answer()
    do {
        let found = try await MKLocalSearch(request: request).start()
        if let hit = found.mapItems.first(where: { digits($0.phoneNumber) == n }) {
            a.exact = [hit.name ?? "?", hit.placemark.locality ?? "", hit.pointOfInterestCategory?.rawValue ?? "", hit.url?.host() ?? ""].joined(separator: " | ")
        }
        a.other = found.mapItems.count
    } catch { a.error = "\((error as NSError).domain) \((error as NSError).code)" }
    a.seconds = (ContinuousClock.now - clock) / .seconds(1)
    return a
}

@main struct Probe {
    @MainActor static func main() async throws {
        let list = try String(contentsOfFile: CommandLine.arguments[1], encoding: .utf8).split(separator: "\n").map { $0.split(separator: "\t", omittingEmptySubsequences: false).map(String.init) }.filter { $0.count >= 2 && $0[1].count == 10 }
        var out = ""
        // Which way of writing the number works best, on numbers that are on another map.
        let known = list.filter { $0[0] == "map" }.prefix(8)
        var best = (0, -1, "none")
        for style in 0..<3 {
            for (name, region) in [("none", nil), ("canada", canada)] as [(String, MKCoordinateRegion?)] {
                var hits = 0, secs: [Double] = []
                for row in known { let a = await ask(row[1], style: style, region: region); if a.exact != nil { hits += 1 }; secs.append(a.seconds); if !a.error.isEmpty { print("ERR", a.error) }; try await Task.sleep(for: .seconds(1.25)) }
                print("FORMAT", style, name, "hits", hits, "of", known.count, "median", secs.sorted()[secs.count / 2])
                if hits > best.1 { best = (style, hits, name) }
            }
        }
        print("BEST", best)
        var tally: [String: (n: Int, hit: Int, secs: [Double], err: Int)] = [:]
        for row in list {
            var a = await ask(row[1], style: best.0, region: best.2 == "none" ? nil : canada)
            if !a.error.isEmpty, a.error != "MKErrorDomain 4" { try await Task.sleep(for: .seconds(20)); a = await ask(row[1], style: best.0, region: best.2 == "none" ? nil : canada) }
            tally[row[0], default: (0, 0, [], 0)].n += 1
            tally[row[0]]!.secs.append(a.seconds)
            if a.exact != nil { tally[row[0]]!.hit += 1 }
            if !a.error.isEmpty, a.error != "MKErrorDomain 4" { tally[row[0]]!.err += 1 }
            out += [row[0], row[1], a.exact ?? "", "\(a.other)", String(format: "%.2f", a.seconds), a.error, row.count > 2 ? row[2] : ""].joined(separator: "\t") + "\n"
            try await Task.sleep(for: .seconds(1.25))
        }
        for (g, t) in tally.sorted(by: { $0.key < $1.key }) { let s = t.secs.sorted(); print("GROUP", g, "asked", t.n, "exact owner", t.hit, "errors", t.err, "median", s[s.count / 2], "slowest", s.last!) }
        try out.write(toFile: CommandLine.arguments[2], atomically: true, encoding: .utf8)
    }
}
