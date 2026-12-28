import SwiftUI

/// The label: black on white, the answer in the largest letters, ten squares, then the facts behind them.
/// Sizes are fixed on purpose. The card has to stay above the answer buttons, whatever text size the phone uses.
struct CardView: View {
    let card: NumberFacts.Card
    let english: Bool
    /// Shown inside the app. While the phone rings, the system prints this line above the card itself.
    var header: String? = nil
    /// Goes with a name that comes from Apple's map.
    var map: UIImage? = nil

    private func say(_ zh: String, _ en: String) -> String { english ? en : zh }

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            if let header {
                HStack(alignment: .firstTextBaseline) {
                    Text(header).font(.system(size: 25, weight: .black))
                    Spacer(minLength: 10)
                    Text(card.number).font(.system(size: 17, weight: .bold))
                }
                .lineLimit(1).minimumScaleFactor(0.6).padding(.bottom, 7)
            }
            Rectangle().frame(height: 11)
            if let map {
                HStack(alignment: .top, spacing: 12) {
                    VStack(alignment: .leading, spacing: 0) { answer }.frame(maxWidth: .infinity, alignment: .leading)
                    Image(uiImage: map).resizable().frame(width: Lookup.mapSize.width, height: Lookup.mapSize.height)
                        .clipShape(RoundedRectangle(cornerRadius: 9))
                        .overlay { RoundedRectangle(cornerRadius: 9).strokeBorder(.black, lineWidth: 1.6) }
                        .padding(.top, 10)
                }
            } else { answer }
            if card.showsParts || !card.blank.isEmpty { squares.padding(.top, 8) }
            Rectangle().frame(height: 4).padding(.top, 9)
            if !card.rows.isEmpty { facts }
        }
        // Always as high as the text needs. Without this, a height rounded down by a fraction of a point made the system shrink the small text by a quarter.
        .fixedSize(horizontal: false, vertical: true)
        .foregroundStyle(.black)
        .padding(EdgeInsets(top: 13, leading: 16, bottom: 8, trailing: 16))
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(.white, in: RoundedRectangle(cornerRadius: 16))
        .environment(\.colorScheme, .light)
        .dynamicTypeSize(.large)
        .accessibilityElement(children: .combine)
    }

    @ViewBuilder
    private var answer: some View {
        Text(card.headline)
            .font(.system(size: headlineSize, weight: .black))
            .lineLimit(2).minimumScaleFactor(0.6)
            .fixedSize(horizontal: false, vertical: true)
            .padding(.top, 8)
        if !card.note.isEmpty {
            Text(card.note).font(.system(size: 15, weight: .semibold)).lineLimit(2).padding(.top, 2)
        }
    }

    /// As large as fits on one line; long shop names go down to 25 points and then take two lines. A map takes a quarter of the width.
    private var headlineSize: CGFloat { min(34, max(25, (map == nil ? 340 : 249) / max(Self.width(card.headline), 1))) }
    static func takesTwoLines(_ headline: String, map: Bool = false) -> Bool { width(headline) * 25 > (map ? 249 : 340) }
    static func noteTakesTwoLines(_ note: String, map: Bool = false) -> Bool { width(note) * 15 > (map ? 256 : 350) }
    private static func width(_ headline: String) -> CGFloat {
        headline.unicodeScalars.reduce(CGFloat(0)) { $0 + ($1.value > 0x2E7F ? 1 : $1.properties.isUppercase ? 0.72 : 0.58) }
    }

    // MARK: Ten squares

    /// Nil for the squares that stay blank.
    private var ten: [NumberFacts.Kind?] {
        let filled: [NumberFacts.Kind?] = card.parts.flatMap { Array(repeating: $0.kind, count: $0.tenths) }
        return filled + Array(repeating: nil, count: max(0, 10 - filled.count))
    }

    private var squares: some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack(spacing: 4) {
                ForEach(0..<10, id: \.self) { Square(kind: ten[$0], radius: 5).frame(height: 29) }
            }
            if card.blank.isEmpty {
                HStack(spacing: 0) {
                    ForEach(card.parts.indices, id: \.self) { i in
                        if i > 0 { Spacer(minLength: 4) }
                        HStack(spacing: 5) {
                            Square(kind: card.parts[i].kind, radius: 2.5).frame(width: 11, height: 11)
                            Text(card.parts[i].name).fontWeight(.semibold)
                            Text("\(card.parts[i].tenths)").fontWeight(.black)
                        }
                    }
                }
                .font(.system(size: 14.5)).lineLimit(1).minimumScaleFactor(0.7)
            } else {
                Text(card.blank).font(.system(size: 14.5, weight: .semibold))
            }
        }
    }

    private struct Square: View {
        let kind: NumberFacts.Kind?, radius: CGFloat
        var body: some View {
            let shape = RoundedRectangle(cornerRadius: radius), thin = radius < 4
            switch kind {
            case .spam: shape.fill(.black)
            case .fake: shape.fill(.black).overlay { Cross().stroke(.white, style: StrokeStyle(lineWidth: thin ? 1.2 : 2.6, lineCap: .round)).padding(thin ? 3 : 8) }
            case .centre: Half().fill(.black).clipShape(shape).overlay { shape.strokeBorder(.black, lineWidth: thin ? 1.1 : 1.6) }
            case .shop: Stripes(gap: thin ? 3.2 : 5.6).stroke(.black, lineWidth: thin ? 1.1 : 1.7).clipShape(shape).overlay { shape.strokeBorder(.black, lineWidth: thin ? 1.1 : 1.6) }
            case .person: shape.strokeBorder(.black, lineWidth: thin ? 1.1 : 1.6)
            case .unsure: shape.fill(Color(white: 0.78)).overlay { shape.strokeBorder(.black, lineWidth: thin ? 1.1 : 1.6) }
            case nil: shape.strokeBorder(Color(white: 0.55), style: StrokeStyle(lineWidth: 1, dash: [2.5, 2.5]))
            }
        }
    }

    /// Half black: between a machine that rings everybody and an office.
    private struct Half: Shape {
        func path(in r: CGRect) -> Path {
            var p = Path()
            p.move(to: CGPoint(x: r.minX, y: r.minY)); p.addLine(to: CGPoint(x: r.maxX, y: r.maxY)); p.addLine(to: CGPoint(x: r.minX, y: r.maxY))
            return p
        }
    }

    private struct Stripes: Shape {
        let gap: CGFloat
        func path(in r: CGRect) -> Path {
            var p = Path(), x = r.minX - r.height
            while x < r.maxX { p.move(to: CGPoint(x: x, y: r.maxY)); p.addLine(to: CGPoint(x: x + r.height, y: r.minY)); x += gap }
            return p
        }
    }

    private struct Cross: Shape {
        func path(in r: CGRect) -> Path {
            let s = min(r.width, r.height) / 2, c = CGPoint(x: r.midX, y: r.midY)
            var p = Path()
            p.move(to: CGPoint(x: c.x - s, y: c.y - s)); p.addLine(to: CGPoint(x: c.x + s, y: c.y + s))
            p.move(to: CGPoint(x: c.x + s, y: c.y - s)); p.addLine(to: CGPoint(x: c.x - s, y: c.y + s))
            return p
        }
    }

    // MARK: Facts

    private var facts: some View {
        VStack(alignment: .leading, spacing: 0) {
            if !card.number.isEmpty {
                HStack {
                    Text(card.parts.count > 1 ? say("按号码推算，号码可伪造", "Estimate only; numbers can be faked") : say("号码可以伪造", "Numbers can be faked"))
                    Spacer()
                    if card.rows.contains(where: { !$0.times.isEmpty }) { Text(say("骚扰号里多常见", "How common in spam")) }
                }
                .font(.system(size: 12, weight: .medium)).lineLimit(1).minimumScaleFactor(0.8).padding(.top, 4)
            }
            ForEach(card.rows.indices, id: \.self) { i in
                if i > 0 { Rectangle().frame(height: 0.7) }
                HStack(alignment: .firstTextBaseline, spacing: 9) {
                    Text(card.rows[i].label).fontWeight(.heavy).layoutPriority(1)
                    Text(card.rows[i].value).fontWeight(.medium).minimumScaleFactor(0.75).layoutPriority(0.5)
                    Spacer(minLength: 4)
                    if !card.rows[i].times.isEmpty { Text(card.rows[i].times).fontWeight(.heavy).layoutPriority(1) }
                }
                .font(.system(size: 15)).lineLimit(1).padding(.vertical, 4)
            }
        }
    }
}

/// The label inside the system's own card, which appears over the ringing call.
struct SystemCard: View {
    let card: NumberFacts.Card, english: Bool
    var map: UIImage? = nil
    /// On an iPhone 13 Pro Max the system shows this much of the card; the rest would be under its "Done" button.
    static let room: CGFloat = 339.5
    var body: some View {
        CardView(card: card.short(english, map: map != nil), english: english, map: map).padding(.horizontal, 10).padding(.vertical, 3)
    }
}

extension NumberFacts.Card {
    /// At most six facts, one less for every further line of text above them: the system shows only so much of the card. A map is as tall as three lines of text, so it leaves four facts, or three.
    /// The place goes first; then facts that are as common among ordinary numbers. How often this caller rang stays.
    func short(_ english: Bool, map: Bool = false) -> NumberFacts.Card {
        let lines = (note.isEmpty ? 0 : CardView.noteTakesTwoLines(note, map: map) ? 2 : 1) + (CardView.takesTwoLines(headline, map: map) ? 1 : 0)
        let most = map ? (lines > 2 ? 3 : 4) : 6 - lines, place = english ? "From" : "归属地", same = english ? "Same" : "差不多"
        var card = self
        if card.rows.count > most, let i = card.rows.firstIndex(where: { $0.label == place }) { card.rows.remove(at: i) }
        while card.rows.count > most { card.rows.remove(at: card.rows.lastIndex { $0.times == same } ?? card.rows.count - 2) }
        return card
    }
}
