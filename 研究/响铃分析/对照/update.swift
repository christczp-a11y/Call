import Foundation
// url FILE PAGE [recent]  prints the address of a page; merge FILE OUT PAGES...  writes the extended list
let a = CommandLine.arguments, c = try Complaints(data: Data(contentsOf: URL(fileURLWithPath: a[2])))
if a[1] == "url" { print(c.page(Int(a[3])!, recent: a.count > 4).absoluteString) } else {
    let t = Date(), r = try c.adding(a[4...].map { try Data(contentsOf: URL(fileURLWithPath: $0)) }); try r.file.write(to: URL(fileURLWithPath: a[3])); let n = try Complaints(data: r.file)
    print("held", c.count, "until", c.published, "now", n.count, "until", n.published, "new", r.new, String(format: "%.0f ms", Date().timeIntervalSince(t) * 1000))
}
