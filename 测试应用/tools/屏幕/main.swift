import SwiftUI

/// What to do on the home-made screen:
///   check            the app's own check, unchanged: compares 1,600 cards with the reference program, measures them, draws the sample cards
///   ring TEXT…       a call with this number rings: draws the system's card for each, in English when ENGLISH is set
///   home STEP…       opens the app, in English; a step is type=NUMBER, press=WORD, wait=SECONDS or picture=NAME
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
                guard let s = try await Ringing.answer(t.replacingOccurrences(of: "\\n", with: "\n")) else { print("no card for \(t)"); continue }
                print(s.title, "|", s.card.headline, "|", s.card.note, "|", s.card.rows.map { "\($0.label) \($0.value) \($0.times)" }.joined(separator: " · "))
                try save(ImageRenderer(content: SystemCard(card: s.card, english: s.english, map: s.map).frame(width: 411).background(Color(white: 0.66))).uiImage, "ring\(n + 1)")
            }
        case "home":
            let screen = Screen(HomeView())
            await screen.start()
            for step in a.dropFirst() {
                let f = step.split(separator: "=", maxSplits: 1).map(String.init), what = f[1]
                switch f[0] {
                case "type": screen.type(what)
                case "press": try screen.press(what)
                case "wait": try await Task.sleep(for: .seconds(Double(what)!))
                case "picture": try save(screen.picture(), what)
                default: print("unknown step \(step)")
                }
            }
        default: print("check | ring TEXT… | home STEP…")
        }
    }
}
