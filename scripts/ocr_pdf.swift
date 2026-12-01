// OCR a scanned PDF with macOS Vision. Usage: swift scripts/ocr_pdf.swift input.pdf output.txt [maxPages]
import Foundation
import PDFKit
import Vision

let args = CommandLine.arguments
guard args.count >= 3, let doc = PDFDocument(url: URL(fileURLWithPath: args[1])) else {
    fputs("usage: ocr_pdf.swift input.pdf output.txt [maxPages]\n", stderr)
    exit(1)
}
let maxPages = args.count > 3 ? Int(args[3])! : doc.pageCount
var out = ""

for i in 0..<min(doc.pageCount, maxPages) {
    guard let page = doc.page(at: i) else { continue }
    let box = page.bounds(for: .mediaBox)
    let scale = 2000.0 / max(box.width, box.height)
    let image = page.thumbnail(of: CGSize(width: box.width * scale, height: box.height * scale), for: .mediaBox)
    guard let cg = image.cgImage(forProposedRect: nil, context: nil, hints: nil) else { continue }

    let request = VNRecognizeTextRequest()
    request.recognitionLanguages = ["ru-RU", "en-US"]
    request.recognitionLevel = .accurate
    try VNImageRequestHandler(cgImage: cg).perform([request])
    let lines = (request.results ?? []).compactMap { $0.topCandidates(1).first?.string }
    out += "--- page \(i + 1) ---\n" + lines.joined(separator: "\n") + "\n\n"
    fputs("page \(i + 1)/\(doc.pageCount)\n", stderr)
}
try out.write(toFile: args[2], atomically: true, encoding: .utf8)
