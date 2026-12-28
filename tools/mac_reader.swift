// Reads text from a photo or a PDF with the text recognition built into macOS. It works offline.
// Build: swiftc -O tools/mac_reader.swift -o runs/mac_reader
// Use:   mac_reader read < file   prints JSON with the found text and its place
//        mac_reader qr < text     prints a PNG with a QR code
import CoreImage
import Foundation
import PDFKit
import Vision

let context = CIContext()
let input = FileHandle.standardInput.readDataToEndOfFile()
func stop(_ text: String) -> Never { FileHandle.standardError.write(Data(text.utf8)); exit(1) }

func recognise(_ image: CIImage, _ languages: [String]) throws -> [[String: Any]] {
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.usesLanguageCorrection = false  // it would "correct" numbers and units
    request.recognitionLanguages = languages
    try VNImageRequestHandler(ciImage: image).perform([request])
    return (request.results ?? []).compactMap { item in
        guard let best = item.topCandidates(1).first else { return nil }
        let b = item.boundingBox  // from 0 to 1, y goes up; the answer uses y from the top
        return ["text": best.string, "x": b.minX, "y": 1 - b.maxY, "w": b.width, "h": b.height]
    }
}

// Three readings of the same picture: as it is, larger, and with more contrast. A number is trusted only if all agree (reading.py).
func view(_ name: String, _ image: CIImage) throws -> [String: Any] {
    let base = image.transformed(by: CGAffineTransform(translationX: -image.extent.minX, y: -image.extent.minY))
    let larger = base.applyingFilter("CILanczosScaleTransform", parameters: ["inputScale": 1.4])
    let sharp = base.applyingFilter("CILanczosScaleTransform", parameters: ["inputScale": 0.8])
        .applyingFilter("CIColorControls", parameters: ["inputContrast": 1.3, "inputSaturation": 0]).applyingFilter("CISharpenLuminance", parameters: ["inputSharpness": 0.8])
    guard let jpeg = context.jpegRepresentation(of: base, colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!) else { stop("cannot draw") }
    return ["name": name, "image": jpeg.base64EncodedString(),
            "first": try recognise(base, ["ru-RU", "en-US"]), "checks": [try recognise(larger, ["en-US"]), try recognise(sharp, ["ru-RU", "en-US"])]]
}

// Finds the sheet of paper and makes it flat, so that the rows are horizontal.
func flatPage(_ image: CIImage) throws -> CIImage? {
    let request = VNDetectDocumentSegmentationRequest()
    try VNImageRequestHandler(ciImage: image).perform([request])
    guard let page = request.results?.first, page.confidence > 0.8 else { return nil }
    let size = image.extent.size
    func point(_ p: CGPoint) -> CIVector { CIVector(x: p.x * size.width, y: p.y * size.height) }
    return image.applyingFilter("CIPerspectiveCorrection", parameters: [
        "inputTopLeft": point(page.topLeft), "inputTopRight": point(page.topRight),
        "inputBottomLeft": point(page.bottomLeft), "inputBottomRight": point(page.bottomRight)])
}

func pdfPages(_ data: Data) -> [CIImage] {
    guard let pdf = PDFDocument(data: data), !pdf.isLocked else { return [] }
    return (0..<min(pdf.pageCount, 3)).compactMap { index in
        guard let page = pdf.page(at: index) else { return nil }
        let size = page.bounds(for: .mediaBox).size, scale = 2000 / max(size.width, size.height, 1)
        let picture = page.thumbnail(of: CGSize(width: size.width * scale, height: size.height * scale), for: .mediaBox)
        return picture.tiffRepresentation.flatMap { CIImage(data: $0) }
    }
}

do {
    switch CommandLine.arguments.dropFirst().first {
    case "read":
        var views: [[String: Any]] = []
        if input.starts(with: Data("%PDF-".utf8)) {
            for page in pdfPages(input) { views.append(try view("page", page)) }
        } else {
            guard let photo = CIImage(data: input) else { stop("cannot read the image") }
            if let page = try flatPage(photo) { views.append(try view("page", page)) }
            views.append(try view("photo", photo))
        }
        FileHandle.standardOutput.write(try JSONSerialization.data(withJSONObject: ["views": views]))
    case "qr":
        let code = CIFilter(name: "CIQRCodeGenerator", parameters: ["inputMessage": input, "inputCorrectionLevel": "M"])!.outputImage!
            .transformed(by: CGAffineTransform(scaleX: 8, y: 8))
        FileHandle.standardOutput.write(context.pngRepresentation(of: code, format: .RGBA8, colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!)!)
    default: stop("use: mac_reader read | qr")
    }
} catch { stop("reading failed") }
