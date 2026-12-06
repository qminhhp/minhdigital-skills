// Đọc chữ trong ảnh bằng bộ đọc chữ có sẵn của macOS (Vision framework). Chỉ Mac.
// Dùng:  ocr [--lang=vi-VN,en-US] <ảnh> [<ảnh> ...]
// Ra màn hình: mỗi ảnh một khối, bắt đầu bằng dòng "===== tên-ảnh =====", sau đó là từng dòng chữ từ trên xuống dưới.
import Foundation
import Vision
import AppKit

var args = Array(CommandLine.arguments.dropFirst())
var ngonNgu = ["vi-VN", "en-US"]
if let i = args.firstIndex(where: { $0.hasPrefix("--lang=") }) {
    ngonNgu = args[i].dropFirst("--lang=".count).split(separator: ",").map(String.init)
    args.remove(at: i)
}
guard !args.isEmpty else {
    FileHandle.standardError.write("cách dùng: ocr [--lang=vi-VN,en-US] <ảnh ...>\n".data(using: .utf8)!)
    exit(1)
}

for path in args {
    guard let img = NSImage(contentsOfFile: path),
          let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
        FileHandle.standardError.write("bỏ qua (không phải ảnh): \(path)\n".data(using: .utf8)!)
        continue
    }

    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.recognitionLanguages = ngonNgu
    request.usesLanguageCorrection = true

    let handler = VNImageRequestHandler(cgImage: cg, options: [:])
    do {
        try handler.perform([request])
    } catch {
        FileHandle.standardError.write("lỗi \(path): \(error)\n".data(using: .utf8)!)
        continue
    }

    let observations = request.results ?? []
    // xếp từ trên xuống dưới, cùng hàng thì từ trái sang phải
    let sorted = observations.sorted { a, b in
        let ay = a.boundingBox.midY, by = b.boundingBox.midY
        if abs(ay - by) > 0.012 { return ay > by }
        return a.boundingBox.minX < b.boundingBox.minX
    }

    print("===== \((path as NSString).lastPathComponent) =====")
    for o in sorted {
        if let top = o.topCandidates(1).first { print(top.string) }
    }
    print("")
}
