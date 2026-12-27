import SwiftUI
extension URL {
    static var applicationSupportDirectory: URL { URL(fileURLWithPath: ProcessInfo.processInfo.environment["HOMEDIR"]!) }
    static var documentsDirectory: URL { applicationSupportDirectory }
}
struct SystemCard: View {
    let card: NumberFacts.Card, english: Bool
    var map: UIImage? = nil
    static let room: CGFloat = 339.5
    func frame(width: CGFloat) -> SystemCard { self }
    func background(_ c: Color) -> SystemCard { self }
}
