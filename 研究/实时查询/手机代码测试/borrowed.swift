import Foundation
// Handmade answers: names that scammers borrow, on their own sites and elsewhere. Prints the card in both languages.
let folder = URL(fileURLWithPath: CommandLine.arguments[1])
let list = try Complaints(data: Data(contentsOf: folder.appendingPathComponent("complaints.bin")))
let zh = try NumberFacts(folder: folder, complaints: list, today: 2553), en = try NumberFacts(folder: folder, complaints: list, today: 2553, english: true)
func show(_ c: NumberFacts.Card) -> String { "\(c.headline) | \(c.note) | \(c.blank) | " + c.parts.map { "\($0.tenths)" }.joined(separator: "/") + " | " + c.rows.map { "\($0.label) \($0.value) \($0.times)" }.joined(separator: " · ") }
let tests: [(String, String?, Bool)] = [("Arctic Air Heating", "arcticairheating.ca", true), ("Post Road Animal Hospital", "postroadvet.ca", true), ("Air Liquide Canada", "airliquide.ca", true), ("Air Canada Vacations", "vacations.aircanada.com", true), ("Air Canada Vacations", "cheap-flight-help.com", false), ("Canada Post", "canadapost-postescanada.ca", true), ("Canada Post Parcel Desk", "parcel-help.net", false),
    ("Microsoft Support", "microsoft-help-desk.com", true), ("Microsoft", "support.microsoft.com", true), ("Amazon Customer Service", "elliott.org", false), ("Amazon Auto Glass", "amazonautoglass.ca", true), ("Amazon.ca", "amazon.ca", true),
    ("Apple Tree Dental", "appletreedental.ca", true), ("Apple Support", "applehelp247.com", true), ("Canada Revenue Agency", "canada.ca", true), ("Canada Revenue Agency", "cra-refunds.com", true), ("RBC Royal Bank", "maps.rbc.com", true), ("RBC Royal Bank", "yelp.ca", false),
    ("Richmond Food Bank", "richmondfoodbank.org", true), ("Prospera Credit Union", "prospera.ca", true), ("Vancouver Police Department", "vpd.ca", true), ("Vancouver Police Department", "facebook.com", false), ("Bell Alliance", "bellalliance.ca", true), ("Bell", "yellowpages.ca", false),
    ("BC Hydro", "bchydro.com", true), ("BC Hydro", "hydro-refund.net", true), ("National Car Rental", "nationalcar.ca", true), ("Air Canada Reservations", "flightdesk.org", false), ("Social Security Administration", "ssa.gov", true), ("Desjardins", "desjardins.com", true), ("Service Canada", "canada.ca", true), ("Canada Post", "yellowpages.ca", false), ("PiShop.ca", "pishop.ca", true)]
for (name, host, own) in tests {
    let t = WebTrace(name: name, host: host, own: own, sites: 1)
    print(name, "<-", host ?? "-", "\n   ", show(zh.card("6136634560", online: .web(t))!)); if CommandLine.arguments.count > 2 { print("   ", show(en.card("6136634560", online: .web(t))!)) }
}
for name in ["RBC Royal Bank", "Ross & Company Interiors", "RCMP Burnaby Detachment"] { print("MAP", name, "\n   ", show(zh.card("6136634560", online: .map(name))!), "\n   ", show(en.card("6136634560", online: .map(name))!)) }
