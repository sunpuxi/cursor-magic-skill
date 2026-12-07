import AppKit
import CoreGraphics
import Foundation
import ImageIO

// Native macOS cursor applier & restorer using CoreGraphics / HIServices (no Mousecape required).
// Usage:
//   macos_apply_bin apply <path/to/theme.cape>
//   macos_apply_bin restore

typealias CGSMainConnectionIDFunc = @convention(c) () -> UInt32
typealias CGSRegisterCursorWithImagesFunc = @convention(c) (
    UInt32,                     // cid
    UnsafePointer<CChar>,       // cursorName
    Bool,                       // setGlobally
    Bool,                       // instantly
    UInt,                       // frameCount
    CFArray,                    // imageArray (CFArray of CGImage)
    CGSize,                     // cursorSize
    CGPoint,                    // hotspot
    UnsafeMutablePointer<Int32>,// seed
    CGRect,                     // bounds
    CGFloat,                    // frameDuration
    Int                         // flags / repeatCount
) -> Int32
typealias CGSRemoveRegisteredCursorFunc = @convention(c) (UInt32, UnsafePointer<CChar>, Bool) -> Int32
typealias CoreCursorUnregisterAllFunc = @convention(c) (UInt32) -> Int32

_ = NSApplication.shared

let cgHandle = dlopen("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics", RTLD_LAZY)
let hiHandle = dlopen("/System/Library/Frameworks/ApplicationServices.framework/Versions/A/Frameworks/HIServices.framework/HIServices", RTLD_LAZY)

func loadSymbol<T>(_ handle: UnsafeMutableRawPointer?, _ name: String, as type: T.Type) -> T? {
    guard let handle = handle, let sym = dlsym(handle, name) else { return nil }
    return unsafeBitCast(sym, to: type)
}

func pngDataToCGImage(_ data: Data) -> CGImage? {
    guard let src = CGImageSourceCreateWithData(data as CFData, nil) else { return nil }
    return CGImageSourceCreateImageAtIndex(src, 0, nil)
}

func renderCanvas(width: Int, height: Int, scale: Int, drawBlock: (CGContext, CGFloat) -> Void) -> CGImage? {
    let pw = width * scale
    let ph = height * scale
    guard let rep = NSBitmapImageRep(
        bitmapDataPlanes: nil,
        pixelsWide: pw,
        pixelsHigh: ph,
        bitsPerSample: 8,
        samplesPerPixel: 4,
        hasAlpha: true,
        isPlanar: false,
        colorSpaceName: .deviceRGB,
        bytesPerRow: 0,
        bitsPerPixel: 0
    ) else { return nil }
    rep.size = NSSize(width: width, height: height)
    NSGraphicsContext.saveGraphicsState()
    if let nsCtx = NSGraphicsContext(bitmapImageRep: rep) {
        NSGraphicsContext.current = nsCtx
        let ctx = nsCtx.cgContext
        ctx.clear(CGRect(x: 0, y: 0, width: width, height: height))
        drawBlock(ctx, CGFloat(scale))
    }
    NSGraphicsContext.restoreGraphicsState()
    return rep.cgImage
}

/// Render authentic macOS classic black arrow with white outline & soft drop shadow.
func makeDefaultMacArrow() -> ([CGImage], CGSize, CGPoint) {
    let w = 24, h = 24
    let drawArrow: (CGContext, CGFloat) -> Void = { ctx, _ in
        // Flip to top-down coordinates for clean cursor geometry
        ctx.translateBy(x: 0, y: CGFloat(h))
        ctx.scaleBy(x: 1, y: -1)

        let path = CGMutablePath()
        path.move(to: CGPoint(x: 4.5, y: 2.5))
        path.addLine(to: CGPoint(x: 4.5, y: 18.5))
        path.addLine(to: CGPoint(x: 8.3, y: 14.8))
        path.addLine(to: CGPoint(x: 11.2, y: 20.6))
        path.addLine(to: CGPoint(x: 13.7, y: 19.4))
        path.addLine(to: CGPoint(x: 10.9, y: 13.7))
        path.addLine(to: CGPoint(x: 15.8, y: 13.7))
        path.closeSubpath()

        // Soft drop shadow
        ctx.saveGState()
        ctx.setShadow(offset: CGSize(width: 0, height: -1.0), blur: 1.8, color: NSColor.black.withAlphaComponent(0.35).cgColor)
        ctx.addPath(path)
        ctx.setStrokeColor(NSColor.white.cgColor)
        ctx.setLineWidth(2.6)
        ctx.setLineJoin(.miter)
        ctx.strokePath()
        ctx.restoreGState()

        // Crisp white border
        ctx.addPath(path)
        ctx.setStrokeColor(NSColor.white.cgColor)
        ctx.setLineWidth(2.4)
        ctx.setLineJoin(.round)
        ctx.strokePath()

        // Classic solid black fill
        ctx.addPath(path)
        ctx.setFillColor(NSColor.black.cgColor)
        ctx.fillPath()
    }
    let imgs = [1, 2].compactMap { renderCanvas(width: w, height: h, scale: $0, drawBlock: drawArrow) }
    return (imgs, CGSize(width: w, height: h), CGPoint(x: 4.5, y: 2.5))
}

/// Render authentic macOS I-Beam text selection cursor.
func makeDefaultMacIBeam() -> ([CGImage], CGSize, CGPoint) {
    let w = 16, h = 24
    let drawIBeam: (CGContext, CGFloat) -> Void = { ctx, _ in
        ctx.translateBy(x: 0, y: CGFloat(h))
        ctx.scaleBy(x: 1, y: -1)
        let drawShape: (CGColor, CGFloat) -> Void = { color, lw in
            ctx.setStrokeColor(color)
            ctx.setLineWidth(lw)
            ctx.setLineCap(.round)
            ctx.move(to: CGPoint(x: 8, y: 4)); ctx.addLine(to: CGPoint(x: 8, y: 20))
            ctx.move(to: CGPoint(x: 5, y: 4)); ctx.addLine(to: CGPoint(x: 11, y: 4))
            ctx.move(to: CGPoint(x: 5, y: 20)); ctx.addLine(to: CGPoint(x: 11, y: 20))
            ctx.strokePath()
        }
        drawShape(NSColor.white.cgColor, 3.2)
        drawShape(NSColor.black.cgColor, 1.4)
    }
    let imgs = [1, 2].compactMap { renderCanvas(width: w, height: h, scale: $0, drawBlock: drawIBeam) }
    return (imgs, CGSize(width: w, height: h), CGPoint(x: 8, y: 12))
}

/// Load an untouched Apple system cursor directly from HIServices Resources/cursors/<folder>/cursor.pdf.
func loadSystemCursorPDF(folder: String) -> ([CGImage], CGSize, CGPoint)? {
    let base = "/System/Library/Frameworks/ApplicationServices.framework/Versions/A/Frameworks/HIServices.framework/Versions/A/Resources/cursors/\(folder)"
    let pdfPath = "\(base)/cursor.pdf"
    let plistPath = "\(base)/info.plist"
    guard let img = NSImage(contentsOfFile: pdfPath) else { return nil }
    let w = max(16, Int(round(img.size.width)))
    let h = max(16, Int(round(img.size.height)))
    var hx: CGFloat = CGFloat(w) / 2.0
    var hy: CGFloat = CGFloat(h) / 2.0
    if let pdata = FileManager.default.contents(atPath: plistPath),
       let pobj = try? PropertyListSerialization.propertyList(from: pdata, options: [], format: nil) as? [String: Any] {
        if let x = pobj["hotx"] as? Double { hx = CGFloat(x) }
        if let y = pobj["hoty"] as? Double { hy = CGFloat(y) }
    }
    let imgs = [1, 2].compactMap { scale in
        renderCanvas(width: w, height: h, scale: scale) { _, _ in
            img.draw(in: NSRect(x: 0, y: 0, width: w, height: h), from: .zero, operation: .sourceOver, fraction: 1.0)
        }
    }
    guard !imgs.isEmpty else { return nil }
    return (imgs, CGSize(width: w, height: h), CGPoint(x: hx, y: hy))
}

guard let getMainCID = loadSymbol(cgHandle, "CGSMainConnectionID", as: CGSMainConnectionIDFunc.self),
      let registerCursor = loadSymbol(cgHandle, "CGSRegisterCursorWithImages", as: CGSRegisterCursorWithImagesFunc.self) else {
    fputs("Error: could not load CoreGraphics cursor symbols\n", stderr)
    exit(1)
}

let cid = getMainCID()
let args = CommandLine.arguments

if args.count >= 2 && args[1] == "restore" {
    // 1. Remove non-built-in overrides first
    if let unregisterAll = loadSymbol(hiHandle, "CoreCursorUnregisterAll", as: CoreCursorUnregisterAllFunc.self) {
        _ = unregisterAll(cid)
    }
    if let removeCursor = loadSymbol(cgHandle, "CGSRemoveRegisteredCursor", as: CGSRemoveRegisteredCursorFunc.self) {
        for name in ["com.apple.cursor.13", "com.apple.cursor.16", "com.apple.cursor.11", "com.apple.cursor.4"] {
            name.withCString { _ = removeCursor(cid, $0, true) }
        }
    }

    // 2. Re-register authentic macOS default Arrow, IBeam, and HIServices system PDF cursors
    let (arrowImgs, arrowSz, arrowHs) = makeDefaultMacArrow()
    let (ibeamImgs, ibeamSz, ibeamHs) = makeDefaultMacIBeam()

    func applyOne(_ id: String, _ imgs: [CGImage], _ sz: CGSize, _ hs: CGPoint) {
        guard !imgs.isEmpty else { return }
        var seed: Int32 = 0
        id.withCString { cstr in
            _ = registerCursor(cid, cstr, true, true, 1, imgs as CFArray, sz, hs, &seed, CGRect(origin: .zero, size: sz), 1.0, 0)
        }
    }

    applyOne("com.apple.coregraphics.Arrow", arrowImgs, arrowSz, arrowHs)
    applyOne("com.apple.coregraphics.IBeam", ibeamImgs, ibeamSz, ibeamHs)
    applyOne("com.apple.coregraphics.Wait", arrowImgs, arrowSz, arrowHs)
    applyOne("com.apple.cursor.4", arrowImgs, arrowSz, arrowHs)

    let hiMappings: [(String, String)] = [
        ("com.apple.cursor.13", "pointinghand"),
        ("com.apple.coregraphics.Crosshair", "cross"),
        ("com.apple.cursor.11", "openhand"),
        ("com.apple.cursor.16", "notallowed"),
    ]
    for (cursorID, folder) in hiMappings {
        if let (imgs, sz, hs) = loadSystemCursorPDF(folder: folder) {
            applyOne(cursorID, imgs, sz, hs)
        }
    }

    print("已恢复 macOS 默认系统鼠标指针！")
    exit(0)
}

guard args.count >= 3 && args[1] == "apply" else {
    fputs("Usage: macos_apply_bin apply <file.cape> | restore\n", stderr)
    exit(1)
}

let capePath = args[2]
guard let plistData = FileManager.default.contents(atPath: capePath),
      let plistObj = try? PropertyListSerialization.propertyList(from: plistData, options: [], format: nil),
      let root = plistObj as? [String: Any],
      let cursors = root["Cursors"] as? [String: [String: Any]] else {
    fputs("Error: failed to read .cape plist at \(capePath)\n", stderr)
    exit(1)
}

var appliedCount = 0
var failedIDs: [String] = []

for (cursorID, entry) in cursors {
    guard let reps = entry["Representations"] as? [Data], !reps.isEmpty else { continue }
    let cgImages = reps.compactMap { pngDataToCGImage($0) }
    guard !cgImages.isEmpty else { continue }

    let w = CGFloat((entry["PointsWide"] as? Double) ?? 32.0)
    let h = CGFloat((entry["PointsHigh"] as? Double) ?? 32.0)
    let hx = CGFloat((entry["HotSpotX"] as? Double) ?? 0.0)
    let hy = CGFloat((entry["HotSpotY"] as? Double) ?? 0.0)
    let frameCount = UInt((entry["FrameCount"] as? Int) ?? 1)
    let frameDuration = CGFloat((entry["FrameDuration"] as? Double) ?? 1.0)

    let size = CGSize(width: w, height: h)
    let hotspot = CGPoint(x: hx, y: hy)
    let bounds = CGRect(origin: .zero, size: size)
    var seed: Int32 = 0

    let err = cursorID.withCString { cstr in
        registerCursor(cid, cstr, true, true, frameCount, cgImages as CFArray, size, hotspot, &seed, bounds, frameDuration, 0)
    }

    if err == 0 {
        appliedCount += 1
    } else {
        failedIDs.append("\(cursorID)(\(err))")
    }
}

if appliedCount > 0 {
    print("已原生应用 \(appliedCount) 个 macOS 全局鼠标指针（无需 Mousecape，随时可点恢复默认）！")
    exit(0)
} else {
    fputs("Error: failed to register cursors: \(failedIDs.joined(separator: ", "))\n", stderr)
    exit(1)
}
