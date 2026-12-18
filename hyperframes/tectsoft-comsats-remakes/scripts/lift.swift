import Vision
import CoreImage
import Foundation
// usage: lift in.jpg out.png -> foreground mask (all instances) at full resolution
let a = CommandLine.arguments
let img = CIImage(contentsOf: URL(fileURLWithPath: a[1]), options: [.applyOrientationProperty: true])!
let h = VNImageRequestHandler(ciImage: img)
let r = VNGenerateForegroundInstanceMaskRequest()
try h.perform([r])
guard let o = r.results?.first else { print("no subject", a[1]); exit(1) }
let buf = try o.generateScaledMaskForImage(forInstances: o.allInstances, from: h)
let m = CIImage(cvPixelBuffer: buf)
let ctx = CIContext()
try ctx.writePNGRepresentation(of: m, to: URL(fileURLWithPath: a[2]), format: .L8, colorSpace: CGColorSpace(name: CGColorSpace.linearGray)!)
print(a[1], o.allInstances.count, m.extent.size)
