import SwiftUI

/// What to do on the home-made screen:
///   check            the app's own check, unchanged: compares 1,600 cards with the reference program, measures them, draws the sample cards
///   ring TEXT…       a call with this number rings: draws the system's card for each, in English when ENGLISH is set
///   page TEXT…       the same on a phone in use: the app's own page, with the banner of the call drawn on top
///   home STEP…       opens the app, in English; a step is call=TEXT (somebody rings), type=NUMBER, press=WORD, wait=SECONDS or picture=NAME
@main struct Run {
    static let folder = URL.documentsDirectory.appending(path: "cards")
    @MainActor static func save(_ i: UIImage?, _ name: String) throws {
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        guard let i else { return print("no picture \(name)") }
        try i.pngData()!.write(to: folder.appending(path: "\(name).png")); print("PICTURE \(name) \(i.size.width) x \(i.size.height)")
    }
    @MainActor static func main() async throws {
        let a = Array(CommandLine.arguments.dropFirst())
        Language.english = a.first == "home" || ProcessInfo.processInfo.environment["ENGLISH"] != nil
        switch a.first {
        case "check":
            await SelfCheck.run()
            print(try String(contentsOf: URL.documentsDirectory.appending(path: "check.txt"), encoding: .utf8))
        case "ring":
            for (n, t) in a.dropFirst().enumerated() {
                let text = t.replacingOccurrences(of: "\\n", with: "\n"), look = Task { await Ringing.look(text) }
                guard let s = try await Ringing.answer(text, look) else { print("no card for \(t)"); continue }
                print(s.title, "|", s.card.headline, "|", s.card.note, "|", s.card.rows.map { "\($0.label) \($0.value) \($0.times)" }.joined(separator: " · "))
                try save(ImageRenderer(content: SystemCard(card: s.card, english: s.english, map: s.map).frame(width: 411).background(Color(white: 0.66))).uiImage, "ring\(n + 1)")
            }
        case "page":
            for (n, t) in a.dropFirst().enumerated() {
                let text = t.replacingOccurrences(of: "\\n", with: "\n"), look = Task { await Ringing.look(text) }
                guard let first = try Ringing.show(text, asking: Lookup.on), let s = try await Ringing.answer(text, look) else { print("no page for \(t)"); continue }
                print("at once", first.card.headline, "|", first.card.rows.map { "\($0.label) \($0.value)" }.joined(separator: " · "), "| then", s.card.headline)
                for (k, c) in [("a", first), ("b", s)] {
                    let page = RingView(shown: c) {}.padding(.top, 47).frame(width: 428, height: 926).background(Color(red: 0.865, green: 0.848, blue: 0.815))
                    try save(ImageRenderer(content: page).uiImage, "page\(n + 1)\(k)")
                }
            }
        case "home":
            let screen = Screen(HomeView())
            await screen.start()
            for step in a.dropFirst() {
                let f = step.split(separator: "=", maxSplits: 1).map(String.init), what = f[1]
                switch f[0] {
                case "call": _ = try Ringing.show(what)
                case "type": screen.type(what)
                case "press": try screen.press(what)
                case "wait": try await Task.sleep(for: .seconds(Double(what)!))
                case "picture": try save(screen.picture(), what)
                default: print("unknown step \(step)")
                }
            }
        default: print("check | ring TEXT… | page TEXT… | home STEP…")
        }
    }
}
