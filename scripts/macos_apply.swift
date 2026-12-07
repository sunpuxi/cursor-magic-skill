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

let standardCursorIDs = [
    "com.apple.coregraphics.Arrow",
    "com.apple.cursor.13",
    "com.apple.coregraphics.IBeam",
    "com.apple.coregraphics.Wait",
    "com.apple.cursor.4",
    "com.apple.cursor.16",
    "com.apple.coregraphics.Crosshair",
    "com.apple.cursor.11",
    "com.apple.cursor.2",
    "com.apple.cursor.3",
]

func loadSymbol<T>(_ handle: UnsafeMutableRawPointer?, _ name: String, as type: T.Type) -> T? {
    guard let handle = handle, let sym = dlsym(handle, name) else { return nil }
    return unsafeBitCast(sym, to: type)
}

func pngDataToCGImage(_ data: Data) -> CGImage? {
    guard let src = CGImageSourceCreateWithData(data as CFData, nil) else { return nil }
    return CGImageSourceCreateImageAtIndex(src, 0, nil)
}

let cgHandle = dlopen("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics", RTLD_LAZY)
let hiHandle = dlopen("/System/Library/Frameworks/ApplicationServices.framework/Versions/A/Frameworks/HIServices.framework/HIServices", RTLD_LAZY)

guard let getMainCID = loadSymbol(cgHandle, "CGSMainConnectionID", as: CGSMainConnectionIDFunc.self) else {
    fputs("Error: could not load CGSMainConnectionID\n", stderr)
    exit(1)
}

let cid = getMainCID()
let args = CommandLine.arguments

func nsImageToCGImages(_ img: NSImage) -> [CGImage] {
    var result: [CGImage] = []
    let w = max(16, Int(round(img.size.width)))
    let h = max(16, Int(round(img.size.height)))
    for scale in [1, 2] {
        let pw = w * scale
        let ph = h * scale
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
        ) else { continue }
        rep.size = NSSize(width: w, height: h)
        NSGraphicsContext.saveGraphicsState()
        NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
        img.draw(in: NSRect(x: 0, y: 0, width: w, height: h), from: .zero, operation: .copy, fraction: 1.0)
        NSGraphicsContext.restoreGraphicsState()
        if let cg = rep.cgImage {
            result.append(cg)
        }
    }
    return result
}

if args.count >= 2 && args[1] == "restore" {
    // 1. Unregister custom overrides first
    if let unregisterAll = loadSymbol(hiHandle, "CoreCursorUnregisterAll", as: CoreCursorUnregisterAllFunc.self) {
        _ = unregisterAll(cid)
    }
    if let removeCursor = loadSymbol(cgHandle, "CGSRemoveRegisteredCursor", as: CGSRemoveRegisteredCursorFunc.self) {
        for name in standardCursorIDs {
            name.withCString { cstr in
                _ = removeCursor(cid, cstr, true)
            }
        }
    }

    // 2. Immediately re-register native Apple system cursors from AppKit so WindowServer updates visually at once
    if let registerCursor = loadSymbol(cgHandle, "CGSRegisterCursorWithImages", as: CGSRegisterCursorWithImagesFunc.self) {
        let defaults: [(String, NSCursor)] = [
            ("com.apple.coregraphics.Arrow", NSCursor.arrow),
            ("com.apple.cursor.13", NSCursor.pointingHand),
            ("com.apple.coregraphics.IBeam", NSCursor.iBeam),
            ("com.apple.coregraphics.Crosshair", NSCursor.crosshair),
            ("com.apple.cursor.11", NSCursor.openHand),
            ("com.apple.cursor.16", NSCursor.operationNotAllowed),
        ]
        for (cursorID, cur) in defaults {
            let imgs = nsImageToCGImages(cur.image)
            guard !imgs.isEmpty else { continue }
            let sz = cur.image.size
            let hs = cur.hotSpot
            let bounds = CGRect(origin: .zero, size: sz)
            var seed: Int32 = 0
            cursorID.withCString { cstr in
                _ = registerCursor(cid, cstr, true, true, 1, imgs as CFArray, sz, hs, &seed, bounds, 1.0, 0)
            }
        }
        // Reset Wait / Busy back to Arrow if previously overridden
        let arrowImgs = nsImageToCGImages(NSCursor.arrow.image)
        if !arrowImgs.isEmpty {
            let sz = NSCursor.arrow.image.size
            let hs = NSCursor.arrow.hotSpot
            let bounds = CGRect(origin: .zero, size: sz)
            var seed: Int32 = 0
            for waitID in ["com.apple.coregraphics.Wait", "com.apple.cursor.4"] {
                waitID.withCString { cstr in
                    _ = registerCursor(cid, cstr, true, true, 1, arrowImgs as CFArray, sz, hs, &seed, bounds, 1.0, 0)
                }
            }
        }
    }

    print("已恢复 macOS 默认系统鼠标指针！")
    exit(0)
}

guard args.count >= 3 && args[1] == "apply" else {
    fputs("Usage: macos_apply_bin apply <file.cape> | restore\n", stderr)
    exit(1)
}

guard let registerCursor = loadSymbol(cgHandle, "CGSRegisterCursorWithImages", as: CGSRegisterCursorWithImagesFunc.self) else {
    fputs("Error: could not load CGSRegisterCursorWithImages\n", stderr)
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

    var cgImages: [CGImage] = []
    for repData in reps {
        if let cgImg = pngDataToCGImage(repData) {
            cgImages.append(cgImg)
        }
    }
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
        registerCursor(
            cid,
            cstr,
            true,
            true,
            frameCount,
            cgImages as CFArray,
            size,
            hotspot,
            &seed,
            bounds,
            frameDuration,
            0
        )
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
