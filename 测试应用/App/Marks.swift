import SwiftUI

/// What the owner of the phone said about earlier callers. The list never leaves the phone.
struct Marks: Codable, Equatable {
    struct Entry: Codable, Equatable {
        let mark: Mark, at: Date
        /// What the card had said when this caller last rang.
        var said: NumberFacts.Card.Said?
    }
    private(set) var all: [String: Entry] = [:]

    private static let file = URL.applicationSupportDirectory.appending(path: "marks.json")
    static func load() -> Marks { (try? JSONDecoder().decode(Marks.self, from: Data(contentsOf: file))) ?? Marks() }
    func save() {
        try? FileManager.default.createDirectory(at: .applicationSupportDirectory, withIntermediateDirectories: true)
        try? JSONEncoder().encode(self).write(to: Self.file, options: [.atomic, .completeFileProtectionUntilFirstUserAuthentication])
    }

    /// Nil takes the word back.
    static func set(_ mark: Mark?, _ key: String, at now: Date = .now) {
        var marks = load()
        let said = CallLog.load().rings.last { $0.key == key && $0.said != nil }?.said
        marks.all[key] = mark.map { Entry(mark: $0, at: now, said: said) }
        marks.save()
    }

    /// The exam on this very phone: of the normal calls, how many the card called spam; of the spam calls, how many it warned about.
    var score: (normal: Int, accused: Int, spam: Int, warned: Int) {
        let known = all.values.filter { $0.said != nil }, normal = known.filter { $0.mark == .normal }, spam = known.filter { $0.mark == .spam }
        return (normal.count, normal.filter { $0.said == .spam }.count, spam.count, spam.filter { $0.said == .spam || $0.said == .careful }.count)
    }
}

/// Two buttons under the card of a call that has rung. A second tap on the same one takes it back.
struct JudgeView: View {
    let key: String, english: Bool
    var changed: () -> Void = {}
    @State private var mark: Mark?

    init(key: String, english: Bool, changed: @escaping () -> Void = {}) {
        self.key = key
        self.english = english
        self.changed = changed
        _mark = State(initialValue: Marks.load().all[key]?.mark)
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text(english ? "Was this a normal call?" : "这通电话是？").font(.system(size: 16, weight: .bold))
            HStack(spacing: 10) {
                button(.normal, english ? "Normal" : "正常")
                button(.spam, english ? "Spam" : "骚扰")
            }
        }
    }

    private func button(_ kind: Mark, _ word: String) -> some View {
        let on = mark == kind
        return Button {
            mark = on ? nil : kind
            Marks.set(mark, key)
            changed()
        } label: {
            Text(word).font(.system(size: 17, weight: .black)).foregroundStyle(on ? Color.white : Color.black)
                .frame(maxWidth: .infinity).frame(height: 46)
                .background(on ? Color.black : Color.clear, in: RoundedRectangle(cornerRadius: 13))
                .overlay { RoundedRectangle(cornerRadius: 13).strokeBorder(.black, lineWidth: 2) }
                .contentShape(Rectangle())
        }
        .buttonStyle(.plain).accessibilityIdentifier("mark-" + kind.rawValue)
    }
}
