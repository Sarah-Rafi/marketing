// Person masks for the talking-head take (macOS Vision). stdin: BGRA frames w x h; stdout: 8-bit masks (w/2) x (h/2), one per frame.
// Build: swiftc -O scripts/person_mask.swift -o <tmp>/person_mask
import CoreImage
import CoreVideo
import Foundation
import Vision
let w = Int(CommandLine.arguments[1])!, h = Int(CommandLine.arguments[2])!
let ow = w / 2, oh = h / 2, n = w * h * 4
var buf = [UInt8](repeating: 0, count: n)
let ctx = CIContext(options: [.workingColorSpace: NSNull()])
let req = VNGeneratePersonSegmentationRequest()
req.qualityLevel = .accurate
req.outputPixelFormat = kCVPixelFormatType_OneComponent8
let seq = VNSequenceRequestHandler()
while fread(&buf, 1, n, stdin) == n {
  try autoreleasepool {
    var pb: CVPixelBuffer?
    CVPixelBufferCreate(nil, w, h, kCVPixelFormatType_32BGRA, [kCVPixelBufferIOSurfacePropertiesKey: [:]] as CFDictionary, &pb)
    CVPixelBufferLockBaseAddress(pb!, [])
    let base = CVPixelBufferGetBaseAddress(pb!)!, stride = CVPixelBufferGetBytesPerRow(pb!)
    buf.withUnsafeBytes { p in for y in 0..<h { memcpy(base + y * stride, p.baseAddress! + y * w * 4, w * 4) } }
    CVPixelBufferUnlockBaseAddress(pb!, [])
    try seq.perform([req], on: pb!)
    let m = CIImage(cvPixelBuffer: req.results!.first!.pixelBuffer)
    let s = m.transformed(by: CGAffineTransform(scaleX: CGFloat(ow) / m.extent.width, y: CGFloat(oh) / m.extent.height))
    var out = [UInt8](repeating: 0, count: ow * oh)
    ctx.render(s, toBitmap: &out, rowBytes: ow, bounds: CGRect(x: 0, y: 0, width: ow, height: oh), format: .R8, colorSpace: nil)
    fwrite(out, 1, out.count, stdout)
  }
}
