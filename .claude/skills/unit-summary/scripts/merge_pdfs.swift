// Merge PDFs in order and add one bookmark per input.
// usage: merge_pdfs OUT.pdf "Title 1" in1.pdf "Title 2" in2.pdf ...
import PDFKit

let a = Array(CommandLine.arguments.dropFirst())
guard a.count >= 3, a.count % 2 == 1 else {
    FileHandle.standardError.write("usage: merge_pdfs OUT.pdf TITLE IN.pdf [TITLE IN.pdf ...]\n".data(using: .utf8)!)
    exit(2)
}
let out = PDFDocument()
var marks: [(String, Int)] = []
var i = 1
while i < a.count {
    let title = a[i], path = a[i + 1]
    guard let d = PDFDocument(url: URL(fileURLWithPath: path)) else {
        FileHandle.standardError.write("cannot open \(path)\n".data(using: .utf8)!)
        exit(1)
    }
    marks.append((title, out.pageCount))
    for p in 0..<d.pageCount { out.insert(d.page(at: p)!, at: out.pageCount) }
    i += 2
}
let root = PDFOutline()
for (title, start) in marks {
    let item = PDFOutline()
    item.label = title
    let page = out.page(at: start)!
    item.destination = PDFDestination(page: page, at: NSPoint(x: 0, y: page.bounds(for: .mediaBox).height))
    root.insertChild(item, at: root.numberOfChildren)
}
out.outlineRoot = root
guard out.write(to: URL(fileURLWithPath: a[0])) else { exit(1) }
print(marks.map { "p\($0.1 + 1)" }.joined(separator: " "), out.pageCount)
