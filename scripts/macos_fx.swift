import AppKit
import Foundation

// Usage: macos_fx_bin [--trail off|star|sakura|ribbon|bubble|snow|coin]
//                     [--click-fx off|firework|ripple|merit]
//                     [--pet] [--pet-image PATH] [--pet-size 52]

class Config {
    var trail: String = "off"
    var clickFx: String = "off"
    var petEnabled: Bool = false
    var petImagePath: String? = nil
    var petSize: CGFloat = 52
}

func parseArgs() -> Config {
    let cfg = Config()
    let args = CommandLine.arguments
    var i = 1
    while i < args.count {
        switch args[i] {
        case "--trail":
            if i + 1 < args.count { cfg.trail = args[i + 1].lowercased(); i += 1 }
        case "--click-fx":
            if i + 1 < args.count { cfg.clickFx = args[i + 1].lowercased(); i += 1 }
        case "--firework":
            cfg.clickFx = "firework"
        case "--pet-image":
            if i + 1 < args.count { cfg.petImagePath = args[i + 1]; i += 1 }
        case "--pet-size":
            if i + 1 < args.count, let v = Double(args[i + 1]) { cfg.petSize = CGFloat(v); i += 1 }
        case "--pet":
            cfg.petEnabled = true
        case "--no-pet":
            cfg.petEnabled = false
        default:
            break
        }
        i += 1
    }
    return cfg
}

enum ParticleKind {
    case star, sakura, spark, bubble, snow, coin, ember, minimalDot
}

struct MinimalTickBurst {
    var x: CGFloat
    var y: CGFloat
    var life: CGFloat
}

struct MinimalPulse {
    var x: CGFloat
    var y: CGFloat
    var life: CGFloat
}

struct LightningBolt {
    var points: [CGPoint]
    var life: CGFloat
    var color: NSColor
}

struct TacticalLock {
    var x: CGFloat
    var y: CGFloat
    var life: CGFloat
}

struct BaguaFormation {
    var x: CGFloat
    var y: CGFloat
    var life: CGFloat
    var rot: CGFloat
}

struct RedStamp {
    var x: CGFloat
    var y: CGFloat
    var text: String
    var angle: CGFloat
    var life: CGFloat
}

struct HexagramFormation {
    var x: CGFloat
    var y: CGFloat
    var life: CGFloat
    var rot: CGFloat
}

struct ConstellationNode {
    var x: CGFloat
    var y: CGFloat
    var vx: CGFloat
    var vy: CGFloat
    var size: CGFloat
    var life: CGFloat
    var major: Bool
    var color: NSColor
}

struct Particle {
    var kind: ParticleKind
    var x: CGFloat
    var y: CGFloat
    var vx: CGFloat
    var vy: CGFloat
    var size: CGFloat
    var rot: CGFloat
    var vrot: CGFloat
    var life: CGFloat
    var decay: CGFloat
    var color: NSColor
}

struct RibbonPoint {
    var x: CGFloat
    var y: CGFloat
    var life: CGFloat
    var hue: CGFloat
}

struct RippleWave {
    var x: CGFloat
    var y: CGFloat
    var radius: CGFloat
    var maxRadius: CGFloat
    var life: CGFloat
    var color: NSColor
    var minimal: Bool = false
}

struct FloatText {
    var x: CGFloat
    var y: CGFloat
    var text: String
    var life: CGFloat
    var color: NSColor
    var fontSize: CGFloat
}

final class FxOverlayView: NSView {
    let config: Config
    var petImage: NSImage?
    var particles: [Particle] = []
    var ribbon: [RibbonPoint] = []
    var ripples: [RippleWave] = []
    var floatTexts: [FloatText] = []
    var bolts: [LightningBolt] = []
    var locks: [TacticalLock] = []
    var baguas: [BaguaFormation] = []
    var stamps: [RedStamp] = []
    var hexagrams: [HexagramFormation] = []
    var starsGraph: [ConstellationNode] = []
    var minimalTicks: [MinimalTickBurst] = []
    var minimalPulses: [MinimalPulse] = []
    var haloPos: NSPoint = NSEvent.mouseLocation
    var haloVel: NSPoint = .zero
    var xianxiaIdx: Int = 0
    var stampIdx: Int = 0
    var tarotIdx: Int = 0
    let xianxiaPhrases = ["修为 +100", "渡劫成功", "御剑飞升", "境界突破", "道心稳固"]
    let stampPhrases = ["已 阅", "准 奏", "驳 回", "准予下班", "禁止蕉绿"]
    let tarotPhrases = ["✦ 水逆退散 ✦", "✦ 今日大吉 ✦", "✦ 好运暴击 ✦", "✦ 桃花 +1 ✦", "✦ 财运亨通 ✦", "✦ 万事顺遂 ✦"]

    var mousePos: NSPoint = NSEvent.mouseLocation
    var lastSpawnPos: NSPoint = NSEvent.mouseLocation
    var lastMoveTime: TimeInterval = ProcessInfo.processInfo.systemUptime
    var prevButtons: Int = 0
    var ribbonHue: CGFloat = 0.0
    var meritIdx: Int = 0

    var petX: CGFloat = 0
    var petY: CGFloat = 0
    var petVX: CGFloat = 0
    var petVY: CGFloat = 0
    var lastZzzTime: TimeInterval = 0

    let starColors: [NSColor] = [
        NSColor(srgbRed: 1.0, green: 0.82, blue: 0.40, alpha: 1),
        NSColor(srgbRed: 1.0, green: 0.42, blue: 0.62, alpha: 1),
        NSColor(srgbRed: 0.48, green: 0.87, blue: 0.95, alpha: 1),
        NSColor(srgbRed: 0.78, green: 0.49, blue: 1.0, alpha: 1),
        NSColor.white,
    ]
    let sakuraColors: [NSColor] = [
        NSColor(srgbRed: 1.0, green: 0.72, blue: 0.77, alpha: 1),
        NSColor(srgbRed: 1.0, green: 0.56, blue: 0.67, alpha: 1),
        NSColor(srgbRed: 1.0, green: 0.84, blue: 0.88, alpha: 1),
        NSColor(srgbRed: 1.0, green: 0.94, blue: 0.95, alpha: 1),
    ]
    let bubbleColors: [NSColor] = [
        NSColor(srgbRed: 0.56, green: 0.86, blue: 1.0, alpha: 1),
        NSColor(srgbRed: 1.0, green: 0.70, blue: 0.88, alpha: 1),
        NSColor(srgbRed: 0.76, green: 0.98, blue: 0.86, alpha: 1),
        NSColor(srgbRed: 0.82, green: 0.76, blue: 1.0, alpha: 1),
    ]
    let fwColors: [NSColor] = [
        NSColor(srgbRed: 1.0, green: 0.36, blue: 0.54, alpha: 1),
        NSColor(srgbRed: 1.0, green: 0.82, blue: 0.40, alpha: 1),
        NSColor(srgbRed: 0.30, green: 0.79, blue: 0.94, alpha: 1),
        NSColor(srgbRed: 0.66, green: 0.90, blue: 0.81, alpha: 1),
        NSColor(srgbRed: 0.78, green: 0.49, blue: 1.0, alpha: 1),
        NSColor(srgbRed: 1.0, green: 0.62, blue: 0.11, alpha: 1),
    ]
    let meritPhrases = ["功德 +1", "暴富 +1", "好运 +1", "摸鱼 +1", "开心 +1"]
    let meritColors: [NSColor] = [
        NSColor(srgbRed: 1.0, green: 0.58, blue: 0.18, alpha: 1),
        NSColor(srgbRed: 1.0, green: 0.38, blue: 0.58, alpha: 1),
        NSColor(srgbRed: 0.18, green: 0.76, blue: 0.56, alpha: 1),
        NSColor(srgbRed: 0.45, green: 0.52, blue: 1.0, alpha: 1),
    ]

    init(frame: NSRect, config: Config) {
        self.config = config
        super.init(frame: frame)
        self.wantsLayer = true
        self.layer?.backgroundColor = NSColor.clear.cgColor
        if let path = config.petImagePath, FileManager.default.fileExists(atPath: path) {
            self.petImage = NSImage(contentsOfFile: path)
        }
        let m = NSEvent.mouseLocation
        self.petX = m.x + 34
        self.petY = m.y - 34
    }

    required init?(coder: NSCoder) { fatalError() }
    override var isOpaque: Bool { false }

    func spawnTrail(at p: NSPoint) {
        switch config.trail {
        case "star":
            for _ in 0..<2 {
                particles.append(Particle(
                    kind: .star, x: p.x + CGFloat.random(in: -5...5), y: p.y + CGFloat.random(in: -5...5),
                    vx: CGFloat.random(in: -1.0...1.0), vy: CGFloat.random(in: -0.9...1.2),
                    size: CGFloat.random(in: 3.5...7.5), rot: CGFloat.random(in: 0...(CGFloat.pi * 2)),
                    vrot: CGFloat.random(in: -0.14...0.14), life: 1.0, decay: 0.028,
                    color: starColors.randomElement()!
                ))
            }
        case "sakura":
            particles.append(Particle(
                kind: .sakura, x: p.x + CGFloat.random(in: -5...5), y: p.y + CGFloat.random(in: -5...5),
                vx: CGFloat.random(in: -1.3...1.3), vy: CGFloat.random(in: -1.6 ... -0.5),
                size: CGFloat.random(in: 5...9), rot: CGFloat.random(in: 0...(CGFloat.pi * 2)),
                vrot: CGFloat.random(in: -0.14...0.14), life: 1.0, decay: 0.015,
                color: sakuraColors.randomElement()!
            ))
        case "bubble":
            particles.append(Particle(
                kind: .bubble, x: p.x + CGFloat.random(in: -6...6), y: p.y + CGFloat.random(in: -6...6),
                vx: CGFloat.random(in: -0.8...0.8), vy: CGFloat.random(in: 0.8...1.9),
                size: CGFloat.random(in: 6...13), rot: 0, vrot: 0, life: 1.0, decay: 0.016,
                color: bubbleColors.randomElement()!
            ))
        case "snow":
            particles.append(Particle(
                kind: .snow, x: p.x + CGFloat.random(in: -8...8), y: p.y + CGFloat.random(in: -4...4),
                vx: CGFloat.random(in: -0.7...0.7), vy: CGFloat.random(in: -1.6 ... -0.6),
                size: CGFloat.random(in: 4.5...8.5), rot: CGFloat.random(in: 0...(.pi)),
                vrot: CGFloat.random(in: -0.06...0.06), life: 1.0, decay: 0.014,
                color: NSColor(srgbRed: 0.86, green: 0.95, blue: 1.0, alpha: 1)
            ))
        case "coin":
            particles.append(Particle(
                kind: .coin, x: p.x + CGFloat.random(in: -6...6), y: p.y,
                vx: CGFloat.random(in: -1.6...1.6), vy: CGFloat.random(in: 1.6...3.2),
                size: CGFloat.random(in: 7...10), rot: 0, vrot: 0.22, life: 1.0, decay: 0.020,
                color: NSColor(srgbRed: 1.0, green: 0.80, blue: 0.16, alpha: 1)
            ))
        case "ember":
            let emberPalette: [NSColor] = [
                NSColor(srgbRed: 1.0, green: 0.42, blue: 0.12, alpha: 1),
                NSColor(srgbRed: 1.0, green: 0.68, blue: 0.18, alpha: 1),
                NSColor(srgbRed: 1.0, green: 0.24, blue: 0.18, alpha: 1),
            ]
            for _ in 0..<2 {
                particles.append(Particle(
                    kind: .ember, x: p.x + CGFloat.random(in: -5...5), y: p.y + CGFloat.random(in: -5...5),
                    vx: CGFloat.random(in: -1.4...1.4), vy: CGFloat.random(in: 0.6...2.2),
                    size: CGFloat.random(in: 2.5...5.5), rot: 0, vrot: 0, life: 1.0, decay: 0.032,
                    color: emberPalette.randomElement()!
                ))
            }
        case "matrix":
            let chars = ["0", "1", "0", "1", ">", "_"]
            floatTexts.append(FloatText(
                x: p.x + CGFloat.random(in: -8...8), y: p.y + CGFloat.random(in: -4...4),
                text: chars.randomElement()!, life: 1.0,
                color: NSColor(srgbRed: 0.18, green: 0.92, blue: 0.46, alpha: 1), fontSize: 13
            ))
        case "lightning":
            // Jagged electric arc between lastSpawnPos and p
            var pts: [CGPoint] = [lastSpawnPos]
            let segs = 4
            for k in 1..<segs {
                let t = CGFloat(k) / CGFloat(segs)
                let jx = lastSpawnPos.x + (p.x - lastSpawnPos.x) * t + CGFloat.random(in: -10...10)
                let jy = lastSpawnPos.y + (p.y - lastSpawnPos.y) * t + CGFloat.random(in: -10...10)
                pts.append(CGPoint(x: jx, y: jy))
            }
            pts.append(p)
            let col = Bool.random()
                ? NSColor(srgbRed: 0.22, green: 0.85, blue: 1.0, alpha: 1)
                : NSColor(srgbRed: 0.68, green: 0.48, blue: 1.0, alpha: 1)
            bolts.append(LightningBolt(points: pts, life: 1.0, color: col))
        case "sword":
            // Cyan-gold spirit motes flying off the sword Qi slash
            let swordCol = Bool.random()
                ? NSColor(srgbRed: 0.20, green: 0.92, blue: 0.84, alpha: 1)
                : NSColor(srgbRed: 1.0, green: 0.84, blue: 0.32, alpha: 1)
            particles.append(Particle(
                kind: .star, x: p.x + CGFloat.random(in: -6...6), y: p.y + CGFloat.random(in: -6...6),
                vx: CGFloat.random(in: -1.4...1.4), vy: CGFloat.random(in: -1.4...1.4),
                size: CGFloat.random(in: 2.5...5.5), rot: CGFloat.random(in: 0...(.pi)),
                vrot: 0.16, life: 1.0, decay: 0.045, color: swordCol
            ))
        case "ink":
            // Occasional shimmering gold-leaf flecks alongside the ink brush stroke
            if Int.random(in: 0...2) == 0 {
                particles.append(Particle(
                    kind: .spark, x: p.x + CGFloat.random(in: -10...10), y: p.y + CGFloat.random(in: -10...10),
                    vx: CGFloat.random(in: -0.6...0.6), vy: CGFloat.random(in: -0.9...0.4),
                    size: CGFloat.random(in: 1.8...3.6), rot: 0, vrot: 0, life: 1.0, decay: 0.024,
                    color: NSColor(srgbRed: 0.98, green: 0.78, blue: 0.26, alpha: 1)
                ))
            }
        case "dots":
            particles.append(Particle(
                kind: .minimalDot, x: p.x, y: p.y,
                vx: 0, vy: 0, size: 3.6, rot: 0, vrot: 0,
                life: 1.0, decay: 0.068,
                color: NSColor(srgbRed: 0.18, green: 0.22, blue: 0.28, alpha: 1)
            ))
        case "constellation":
            let palette: [NSColor] = [
                NSColor(srgbRed: 1.0, green: 0.86, blue: 0.44, alpha: 1),
                NSColor(srgbRed: 0.80, green: 0.64, blue: 1.0, alpha: 1),
                NSColor(srgbRed: 0.96, green: 0.94, blue: 1.0, alpha: 1),
            ]
            let isMajor = Int.random(in: 0...2) == 0
            starsGraph.append(ConstellationNode(
                x: p.x + CGFloat.random(in: -10...10),
                y: p.y + CGFloat.random(in: -10...10),
                vx: CGFloat.random(in: -0.22...0.22),
                vy: CGFloat.random(in: -0.22...0.22),
                size: isMajor ? CGFloat.random(in: 5.0...7.2) : CGFloat.random(in: 3.0...4.6),
                life: 1.0,
                major: isMajor,
                color: palette.randomElement()!
            ))
            if starsGraph.count > 28 { starsGraph.removeFirst(starsGraph.count - 28) }
        default:
            break
        }
    }

    func spawnClickFx(at p: NSPoint) {
        switch config.clickFx {
        case "ring":
            ripples.append(RippleWave(
                x: p.x, y: p.y, radius: 3, maxRadius: 22, life: 1.0,
                color: NSColor(srgbRed: 0.12, green: 0.16, blue: 0.23, alpha: 1),
                minimal: true
            ))
        case "ticks":
            minimalTicks.append(MinimalTickBurst(x: p.x, y: p.y, life: 1.0))
        case "pulse":
            minimalPulses.append(MinimalPulse(x: p.x, y: p.y, life: 1.0))
        case "firework":
            let n = 22
            for i in 0..<n {
                let angle = (CGFloat.pi * 2.0 * CGFloat(i)) / CGFloat(n) + CGFloat.random(in: -0.2...0.2)
                let speed = CGFloat.random(in: 2.2...6.2)
                particles.append(Particle(
                    kind: .spark, x: p.x, y: p.y,
                    vx: cos(angle) * speed, vy: sin(angle) * speed,
                    size: CGFloat.random(in: 2.6...5.4), rot: 0, vrot: 0,
                    life: 1.0, decay: CGFloat.random(in: 0.020...0.034),
                    color: fwColors.randomElement()!
                ))
            }
        case "ripple":
            ripples.append(RippleWave(
                x: p.x, y: p.y, radius: 6, maxRadius: 46, life: 1.0,
                color: NSColor(srgbRed: 0.30, green: 0.72, blue: 1.0, alpha: 1)
            ))
            ripples.append(RippleWave(
                x: p.x, y: p.y, radius: 2, maxRadius: 30, life: 0.85,
                color: NSColor(srgbRed: 1.0, green: 0.45, blue: 0.68, alpha: 1)
            ))
        case "merit":
            let phrase = meritPhrases[meritIdx % meritPhrases.count]
            let color = meritColors[meritIdx % meritColors.count]
            meritIdx += 1
            floatTexts.append(FloatText(
                x: p.x - 22, y: p.y + 12, text: phrase, life: 1.0, color: color, fontSize: 16
            ))
        case "target":
            locks.append(TacticalLock(x: p.x, y: p.y, life: 1.0))
            ripples.append(RippleWave(
                x: p.x, y: p.y, radius: 4, maxRadius: 38, life: 0.9,
                color: NSColor(srgbRed: 0.13, green: 0.83, blue: 0.93, alpha: 1)
            ))
        case "bagua":
            baguas.append(BaguaFormation(x: p.x, y: p.y, life: 1.0, rot: CGFloat.random(in: 0...(.pi / 4))))
            ripples.append(RippleWave(
                x: p.x, y: p.y, radius: 10, maxRadius: 72, life: 1.0,
                color: NSColor(srgbRed: 0.98, green: 0.78, blue: 0.24, alpha: 1)
            ))
        case "tribulation":
            // Dramatic jagged heavenly thunderbolt striking down from sky to click point
            let startX = p.x + CGFloat.random(in: -28...28)
            let startY = p.y + 185.0
            var mainBolt: [CGPoint] = [CGPoint(x: startX, y: startY)]
            let steps = 7
            for k in 1..<steps {
                let t = CGFloat(k) / CGFloat(steps)
                let bx = startX + (p.x - startX) * t + CGFloat.random(in: -18...18)
                let by = startY + (p.y - startY) * t
                mainBolt.append(CGPoint(x: bx, y: by))
            }
            mainBolt.append(p)
            bolts.append(LightningBolt(points: mainBolt, life: 1.25, color: NSColor(srgbRed: 0.72, green: 0.36, blue: 1.0, alpha: 1)))
            // Side fork branch
            let mid = mainBolt[3]
            let forkEnd = CGPoint(x: mid.x + CGFloat.random(in: -48...48), y: mid.y - 52)
            bolts.append(LightningBolt(points: [mid, CGPoint(x: (mid.x + forkEnd.x) / 2 + CGFloat.random(in: -10...10), y: (mid.y + forkEnd.y) / 2), forkEnd], life: 1.0, color: NSColor(srgbRed: 1.0, green: 0.84, blue: 0.32, alpha: 1)))
            // Ground impact ring + golden-purple sparks
            ripples.append(RippleWave(x: p.x, y: p.y, radius: 6, maxRadius: 56, life: 1.0, color: NSColor(srgbRed: 0.78, green: 0.46, blue: 1.0, alpha: 1)))
            for i in 0..<14 {
                let a = (CGFloat.pi * 2.0 * CGFloat(i)) / 14.0 + CGFloat.random(in: -0.2...0.2)
                let sp = CGFloat.random(in: 2.0...5.5)
                particles.append(Particle(
                    kind: .spark, x: p.x, y: p.y, vx: cos(a) * sp, vy: sin(a) * sp,
                    size: CGFloat.random(in: 2.2...4.6), rot: 0, vrot: 0, life: 1.0, decay: 0.032,
                    color: i % 2 == 0 ? NSColor(srgbRed: 1.0, green: 0.85, blue: 0.35, alpha: 1) : NSColor(srgbRed: 0.74, green: 0.42, blue: 1.0, alpha: 1)
                ))
            }
            let phrase = xianxiaPhrases[xianxiaIdx % xianxiaPhrases.count]
            xianxiaIdx += 1
            floatTexts.append(FloatText(
                x: p.x - 28, y: p.y + 18, text: phrase, life: 1.0,
                color: NSColor(srgbRed: 1.0, green: 0.78, blue: 0.22, alpha: 1), fontSize: 16
            ))
        case "stamp":
            let text = stampPhrases[stampIdx % stampPhrases.count]
            stampIdx += 1
            stamps.append(RedStamp(
                x: p.x, y: p.y, text: text,
                angle: CGFloat.random(in: -0.22...0.22),
                life: 1.0
            ))
        case "tarot":
            hexagrams.append(HexagramFormation(
                x: p.x, y: p.y, life: 1.0, rot: CGFloat.random(in: 0...(.pi / 3))
            ))
            let fortune = tarotPhrases[tarotIdx % tarotPhrases.count]
            tarotIdx += 1
            floatTexts.append(FloatText(
                x: p.x - 42, y: p.y + 20, text: fortune, life: 1.0,
                color: NSColor(srgbRed: 0.72, green: 0.46, blue: 1.0, alpha: 1), fontSize: 15
            ))
            for i in 0..<8 {
                let a = (CGFloat.pi * 2.0 * CGFloat(i)) / 8.0
                particles.append(Particle(
                    kind: .star, x: p.x + cos(a) * 14, y: p.y + sin(a) * 14,
                    vx: cos(a) * 1.6, vy: sin(a) * 1.6,
                    size: 4.5, rot: a, vrot: 0.1, life: 1.0, decay: 0.03,
                    color: i % 2 == 0
                        ? NSColor(srgbRed: 1.0, green: 0.84, blue: 0.38, alpha: 1)
                        : NSColor(srgbRed: 0.80, green: 0.60, blue: 1.0, alpha: 1)
                ))
            }
        default:
            break
        }
    }

    func step() {
        let now = ProcessInfo.processInfo.systemUptime
        let globalMouse = NSEvent.mouseLocation
        let origin = self.window?.frame.origin ?? .zero
        let localMouse = NSPoint(x: globalMouse.x - origin.x, y: globalMouse.y - origin.y)

        let moved = hypot(localMouse.x - mousePos.x, localMouse.y - mousePos.y)
        if moved > 0.5 {
            mousePos = localMouse
            lastMoveTime = now
            if config.trail == "ribbon" || config.trail == "sword" || config.trail == "ink" || config.trail == "hairline" {
                ribbonHue = (ribbonHue + 0.015).truncatingRemainder(dividingBy: 1.0)
                ribbon.append(RibbonPoint(x: localMouse.x, y: localMouse.y, life: 1.0, hue: ribbonHue))
                let maxPts = (config.trail == "hairline") ? 14 : ((config.trail == "sword") ? 18 : 26)
                if ribbon.count > maxPts { ribbon.removeFirst(ribbon.count - maxPts) }
            }
        }

        // Smooth damped halo tracking
        let dxH = localMouse.x - haloPos.x
        let dyH = localMouse.y - haloPos.y
        haloVel = NSPoint(x: dxH * 0.28, y: dyH * 0.28)
        haloPos = NSPoint(x: haloPos.x + haloVel.x, y: haloPos.y + haloVel.y)

        let minDist: CGFloat = (config.trail == "constellation")
            ? 24.0
            : (config.trail == "dots" ? 14.0 : ((config.trail == "bubble" || config.trail == "coin") ? 18.0 : 8.5))
        if hypot(localMouse.x - lastSpawnPos.x, localMouse.y - lastSpawnPos.y) >= minDist {
            spawnTrail(at: localMouse)
            lastSpawnPos = localMouse
        }

        let buttons = NSEvent.pressedMouseButtons
        if buttons != 0 && prevButtons == 0 {
            spawnClickFx(at: localMouse)
        }
        prevButtons = buttons

        // Update ribbon
        let ribbonDecay: CGFloat = (config.trail == "hairline") ? 0.085 : 0.045
        ribbon = ribbon.compactMap { pt in
            var n = pt
            n.life -= ribbonDecay
            return n.life > 0 ? n : nil
        }

        // Update ripples
        ripples = ripples.compactMap { r in
            var n = r
            n.life -= n.minimal ? 0.068 : 0.036
            n.radius = n.maxRadius * (1.0 - n.life * n.life)
            return n.life > 0 ? n : nil
        }
        minimalTicks = minimalTicks.compactMap { t in
            var n = t
            n.life -= 0.075
            return n.life > 0 ? n : nil
        }
        minimalPulses = minimalPulses.compactMap { p in
            var n = p
            n.life -= 0.062
            return n.life > 0 ? n : nil
        }

        // Update lightning bolts, tactical locks & Bagua formations
        bolts = bolts.compactMap { b in
            var n = b
            n.life -= 0.075
            return n.life > 0 ? n : nil
        }
        locks = locks.compactMap { l in
            var n = l
            n.life -= 0.045
            return n.life > 0 ? n : nil
        }
        baguas = baguas.compactMap { g in
            var n = g
            n.life -= 0.022
            n.rot += 0.032
            return n.life > 0 ? n : nil
        }
        stamps = stamps.compactMap { s in
            var n = s
            n.life -= 0.016
            return n.life > 0 ? n : nil
        }
        hexagrams = hexagrams.compactMap { h in
            var n = h
            n.life -= 0.020
            n.rot -= 0.028
            return n.life > 0 ? n : nil
        }
        starsGraph = starsGraph.compactMap { nd in
            var n = nd
            n.x += n.vx
            n.y += n.vy
            n.life -= 0.015
            return n.life > 0 ? n : nil
        }

        // Update particles
        var nextParticles: [Particle] = []
        nextParticles.reserveCapacity(particles.count)
        for var p in particles {
            p.x += p.vx
            p.y += p.vy
            p.rot += p.vrot
            switch p.kind {
            case .spark:
                p.vx *= 0.94
                p.vy = p.vy * 0.94 - 0.11
            case .sakura, .snow:
                p.vx += sin(CGFloat(now) * 4.0 + p.rot) * 0.025
            case .bubble:
                p.vx += sin(CGFloat(now) * 3.0 + p.size) * 0.03
            case .coin:
                p.vy -= 0.16
            case .ember:
                p.vx *= 0.96
                p.vy += 0.04
            case .minimalDot, .star:
                break
            }
            p.life -= p.decay
            if p.life > 0 { nextParticles.append(p) }
        }
        particles = nextParticles

        // Update spring-physics pet follower
        if config.petEnabled && petImage != nil {
            let targetX = localMouse.x + 34
            let targetY = localMouse.y - 34
            petVX = (petVX + (targetX - petX) * 0.09) * 0.78
            petVY = (petVY + (targetY - petY) * 0.09) * 0.78
            petX += petVX
            petY += petVY

            let speed = hypot(petVX, petVY)
            let isIdle = (now - lastMoveTime) > 1.5 && speed < 0.4
            if isIdle && (now - lastZzzTime) > 0.9 {
                lastZzzTime = now
                floatTexts.append(FloatText(
                    x: petX + 18, y: petY + 22, text: "z", life: 1.0,
                    color: NSColor(srgbRed: 1.0, green: 0.42, blue: 0.62, alpha: 1), fontSize: 13
                ))
            }
        }

        // Update floating texts (merit + matrix + Zzz)
        floatTexts = floatTexts.compactMap { t in
            var n = t
            let isMatrix = (t.text == "0" || t.text == "1" || t.text == ">" || t.text == "_")
            if isMatrix {
                n.y -= 1.35
                n.life -= 0.028
            } else {
                n.y += (t.fontSize > 14 ? 0.95 : 0.55)
                n.x += (t.fontSize > 14 ? 0.0 : 0.22)
                n.life -= 0.018
            }
            return n.life > 0 ? n : nil
        }

        self.needsDisplay = true
    }

    private func drawStar(ctx: CGContext, p: Particle) {
        let r = p.size * (0.4 + p.life * 0.6)
        ctx.saveGState()
        ctx.translateBy(x: p.x, y: p.y)
        ctx.rotate(by: p.rot)
        ctx.setAlpha(p.life)
        ctx.setFillColor(p.color.cgColor)
        ctx.beginPath()
        for i in 0..<4 {
            let a1 = CGFloat(i) * .pi / 2.0
            let a2 = a1 + .pi / 4.0
            let p1 = CGPoint(x: cos(a1) * r, y: sin(a1) * r)
            let p2 = CGPoint(x: cos(a2) * (r * 0.34), y: sin(a2) * (r * 0.34))
            if i == 0 { ctx.move(to: p1) } else { ctx.addLine(to: p1) }
            ctx.addLine(to: p2)
        }
        ctx.closePath()
        ctx.fillPath()
        ctx.restoreGState()
    }

    private func drawSnow(ctx: CGContext, p: Particle) {
        let r = p.size * (0.5 + p.life * 0.5)
        ctx.saveGState()
        ctx.translateBy(x: p.x, y: p.y)
        ctx.rotate(by: p.rot)
        ctx.setAlpha(p.life * 0.92)
        ctx.setStrokeColor(p.color.cgColor)
        ctx.setLineWidth(1.6)
        ctx.setLineCap(.round)
        for i in 0..<3 {
            let a = CGFloat(i) * .pi / 3.0
            ctx.move(to: CGPoint(x: -cos(a) * r, y: -sin(a) * r))
            ctx.addLine(to: CGPoint(x: cos(a) * r, y: sin(a) * r))
        }
        ctx.strokePath()
        ctx.restoreGState()
    }

    override func draw(_ dirtyRect: NSRect) {
        guard let ctx = NSGraphicsContext.current?.cgContext else { return }
        ctx.clear(dirtyRect)

        // 0.5 Draw minimalist frosted soft halo
        if config.trail == "halo" {
            let speed = hypot(haloVel.x, haloVel.y)
            let stretch = min(1.45, 1.0 + speed * 0.025)
            let squash = 1.0 / sqrt(stretch)
            let angle = atan2(haloVel.y, haloVel.x)
            let baseR: CGFloat = 15.0 + min(4.0, speed * 0.12)
            ctx.saveGState()
            ctx.translateBy(x: haloPos.x, y: haloPos.y)
            if speed > 0.6 { ctx.rotate(by: angle) }
            ctx.scaleBy(x: stretch, y: squash)
            let rect = CGRect(x: -baseR, y: -baseR, width: baseR * 2, height: baseR * 2)
            ctx.setFillColor(NSColor(srgbRed: 0.58, green: 0.64, blue: 0.72, alpha: 0.16).cgColor)
            ctx.fillEllipse(in: rect)
            ctx.setStrokeColor(NSColor(srgbRed: 1.0, green: 1.0, blue: 1.0, alpha: 0.36).cgColor)
            ctx.setLineWidth(1.0)
            ctx.strokeEllipse(in: rect)
            ctx.restoreGState()
        }

        // 1. Draw ribbon / sword Qi / calligraphy ink / hairline trails
        if ribbon.count >= 2 {
            ctx.saveGState()
            ctx.setLineCap(.round)
            ctx.setLineJoin(.round)
            for i in 1..<ribbon.count {
                let a = ribbon[i - 1]
                let b = ribbon[i]
                if config.trail == "hairline" {
                    // Dual-contrast 1.5px minimalist pen hairline
                    ctx.setStrokeColor(NSColor(srgbRed: 1.0, green: 1.0, blue: 1.0, alpha: b.life * 0.45).cgColor)
                    ctx.setLineWidth(3.2)
                    ctx.beginPath(); ctx.move(to: CGPoint(x: a.x, y: a.y)); ctx.addLine(to: CGPoint(x: b.x, y: b.y)); ctx.strokePath()
                    ctx.setStrokeColor(NSColor(srgbRed: 0.12, green: 0.16, blue: 0.23, alpha: b.life * 0.85).cgColor)
                    ctx.setLineWidth(max(0.8, b.life * 1.6))
                    ctx.beginPath(); ctx.move(to: CGPoint(x: a.x, y: a.y)); ctx.addLine(to: CGPoint(x: b.x, y: b.y)); ctx.strokePath()
                } else if config.trail == "sword" {
                    // Outer jade-cyan glow + razor-sharp white core
                    ctx.setStrokeColor(NSColor(srgbRed: 0.16, green: 0.88, blue: 0.80, alpha: b.life * 0.50).cgColor)
                    ctx.setLineWidth(max(2.0, b.life * 15.0))
                    ctx.beginPath(); ctx.move(to: CGPoint(x: a.x, y: a.y)); ctx.addLine(to: CGPoint(x: b.x, y: b.y)); ctx.strokePath()
                    ctx.setStrokeColor(NSColor(srgbRed: 0.94, green: 1.0, blue: 0.98, alpha: b.life * 0.95).cgColor)
                    ctx.setLineWidth(max(1.0, b.life * 4.5))
                    ctx.beginPath(); ctx.move(to: CGPoint(x: a.x, y: a.y)); ctx.addLine(to: CGPoint(x: b.x, y: b.y)); ctx.strokePath()
                } else if config.trail == "ink" {
                    // Sumi-e ink brush stroke with golden edge shimmer
                    ctx.setStrokeColor(NSColor(srgbRed: 0.08, green: 0.09, blue: 0.12, alpha: b.life * 0.72).cgColor)
                    ctx.setLineWidth(max(2.0, b.life * 13.0))
                    ctx.beginPath(); ctx.move(to: CGPoint(x: a.x, y: a.y)); ctx.addLine(to: CGPoint(x: b.x, y: b.y)); ctx.strokePath()
                } else {
                    let col = NSColor(hue: b.hue, saturation: 0.78, brightness: 1.0, alpha: b.life * 0.85)
                    ctx.setStrokeColor(col.cgColor)
                    ctx.setLineWidth(max(1.5, b.life * 9.0))
                    ctx.beginPath(); ctx.move(to: CGPoint(x: a.x, y: a.y)); ctx.addLine(to: CGPoint(x: b.x, y: b.y)); ctx.strokePath()
                }
            }
            ctx.restoreGState()
        }

        // 1.2 Draw constellation star-chart lines & nodes
        if !starsGraph.isEmpty {
            ctx.saveGState()
            let linkDist: CGFloat = 96.0
            for i in 0..<starsGraph.count {
                for j in (i + 1)..<starsGraph.count {
                    let a = starsGraph[i]
                    let b = starsGraph[j]
                    let d = hypot(a.x - b.x, a.y - b.y)
                    if d < linkDist {
                        let alpha = min(a.life, b.life) * (1.0 - d / linkDist) * 0.68
                        ctx.setStrokeColor(NSColor(srgbRed: 0.96, green: 0.82, blue: 0.46, alpha: alpha).cgColor)
                        ctx.setLineWidth(1.25)
                        ctx.beginPath()
                        ctx.move(to: CGPoint(x: a.x, y: a.y))
                        ctx.addLine(to: CGPoint(x: b.x, y: b.y))
                        ctx.strokePath()
                    }
                }
            }
            for nd in starsGraph {
                if nd.major {
                    let hr = nd.size * 1.9
                    ctx.setStrokeColor(nd.color.withAlphaComponent(nd.life * 0.42).cgColor)
                    ctx.setLineWidth(1.0)
                    ctx.strokeEllipse(in: CGRect(x: nd.x - hr, y: nd.y - hr, width: hr * 2, height: hr * 2))
                }
                let starP = Particle(
                    kind: .star, x: nd.x, y: nd.y, vx: 0, vy: 0,
                    size: nd.size, rot: 0, vrot: 0, life: nd.life, decay: 0, color: nd.color
                )
                drawStar(ctx: ctx, p: starP)
            }
            ctx.restoreGState()
        }

        // 1.4 Draw Tarot Hexagram (六芒星) formations & Imperial Vermilion Red Stamps
        for h in hexagrams {
            let progress = 1.0 - h.life
            let r = 16.0 + progress * 44.0
            let violet = NSColor(srgbRed: 0.72, green: 0.48, blue: 1.0, alpha: h.life * 0.90).cgColor
            let gold = NSColor(srgbRed: 1.0, green: 0.84, blue: 0.36, alpha: h.life * 0.92).cgColor
            ctx.saveGState()
            ctx.translateBy(x: h.x, y: h.y)
            ctx.rotate(by: h.rot)
            ctx.setStrokeColor(NSColor(srgbRed: 0.76, green: 0.56, blue: 1.0, alpha: h.life * 0.32).cgColor)
            ctx.setLineWidth(5.0)
            ctx.strokeEllipse(in: CGRect(x: -r, y: -r, width: r * 2, height: r * 2))
            ctx.setStrokeColor(violet)
            ctx.setLineWidth(1.7)
            ctx.strokeEllipse(in: CGRect(x: -r, y: -r, width: r * 2, height: r * 2))
            ctx.strokeEllipse(in: CGRect(x: -r * 0.48, y: -r * 0.48, width: r * 0.96, height: r * 0.96))
            // Interlocking equilateral triangles (Hexagram)
            ctx.setStrokeColor(gold)
            ctx.setLineWidth(1.9)
            for offset in [0.0, CGFloat.pi] {
                ctx.beginPath()
                for k in 0..<3 {
                    let a = offset + CGFloat(k) * (2.0 * .pi / 3.0)
                    let pt = CGPoint(x: cos(a) * r * 0.92, y: sin(a) * r * 0.92)
                    if k == 0 { ctx.move(to: pt) } else { ctx.addLine(to: pt) }
                }
                ctx.closePath()
                ctx.strokePath()
            }
            ctx.restoreGState()
        }

        for s in stamps {
            // Crisp stamp punch-down scale in first ~0.12 life
            let scale: CGFloat = s.life > 0.88 ? (1.0 + (s.life - 0.88) * 2.2) : 1.0
            let alpha = min(1.0, s.life * 1.25)
            let vermilion = NSColor(srgbRed: 0.86, green: 0.14, blue: 0.14, alpha: alpha)
            let isLong = s.text.count >= 4
            let w: CGFloat = isLong ? 82.0 : 62.0
            let h: CGFloat = 36.0
            ctx.saveGState()
            ctx.translateBy(x: s.x, y: s.y)
            ctx.rotate(by: s.angle)
            ctx.scaleBy(x: scale, y: scale)
            // Subtle warm paper backing tint so red stamp pops on dark & light screens
            let outerRect = CGRect(x: -w / 2, y: -h / 2, width: w, height: h)
            let innerRect = outerRect.insetBy(dx: 3.5, dy: 3.5)
            let outerPath = CGPath(roundedRect: outerRect, cornerWidth: 5, cornerHeight: 5, transform: nil)
            let innerPath = CGPath(roundedRect: innerRect, cornerWidth: 3, cornerHeight: 3, transform: nil)
            ctx.addPath(outerPath)
            ctx.setFillColor(NSColor(srgbRed: 1.0, green: 0.96, blue: 0.94, alpha: alpha * 0.82).cgColor)
            ctx.fillPath()
            ctx.addPath(outerPath)
            ctx.setStrokeColor(vermilion.cgColor)
            ctx.setLineWidth(2.8)
            ctx.strokePath()
            ctx.addPath(innerPath)
            ctx.setLineWidth(1.1)
            ctx.strokePath()

            let attrs: [NSAttributedString.Key: Any] = [
                .font: NSFont.boldSystemFont(ofSize: isLong ? 14.5 : 16.0),
                .foregroundColor: vermilion,
            ]
            let nsStr = NSString(string: s.text)
            let tSize = nsStr.size(withAttributes: attrs)
            nsStr.draw(at: NSPoint(x: -tSize.width / 2, y: -tSize.height / 2), withAttributes: attrs)
            ctx.restoreGState()
        }

        // 1.5 Draw rotating golden Bagua magic formations
        for g in baguas {
            let progress = 1.0 - g.life
            let r = 18.0 + progress * 44.0
            let gold = NSColor(srgbRed: 0.99, green: 0.78, blue: 0.22, alpha: g.life * 0.92).cgColor
            let softGold = NSColor(srgbRed: 1.0, green: 0.88, blue: 0.48, alpha: g.life * 0.35).cgColor
            ctx.saveGState()
            ctx.translateBy(x: g.x, y: g.y)
            ctx.rotate(by: g.rot)
            // Outer & inner glowing rune rings
            ctx.setStrokeColor(softGold); ctx.setLineWidth(5.0)
            ctx.strokeEllipse(in: CGRect(x: -r, y: -r, width: r * 2, height: r * 2))
            ctx.setStrokeColor(gold); ctx.setLineWidth(1.8)
            ctx.strokeEllipse(in: CGRect(x: -r, y: -r, width: r * 2, height: r * 2))
            ctx.strokeEllipse(in: CGRect(x: -r * 0.56, y: -r * 0.56, width: r * 1.12, height: r * 1.12))
            // Octagon frame
            let octR = r * 0.86
            ctx.beginPath()
            for i in 0..<8 {
                let a = CGFloat(i) * .pi / 4.0 + .pi / 8.0
                let pt = CGPoint(x: cos(a) * octR, y: sin(a) * octR)
                if i == 0 { ctx.move(to: pt) } else { ctx.addLine(to: pt) }
            }
            ctx.closePath(); ctx.strokePath()
            // 8 Trigram bar markers around the ring
            for i in 0..<8 {
                ctx.saveGState()
                ctx.rotate(by: CGFloat(i) * .pi / 4.0)
                for bar in 0..<3 {
                    let y = r * (0.64 + CGFloat(bar) * 0.08)
                    let halfW = r * 0.14
                    if (i + bar) % 2 == 0 {
                        ctx.move(to: CGPoint(x: -halfW, y: y)); ctx.addLine(to: CGPoint(x: halfW, y: y))
                    } else {
                        ctx.move(to: CGPoint(x: -halfW, y: y)); ctx.addLine(to: CGPoint(x: -2.0, y: y))
                        ctx.move(to: CGPoint(x: 2.0, y: y)); ctx.addLine(to: CGPoint(x: halfW, y: y))
                    }
                }
                ctx.strokePath()
                ctx.restoreGState()
            }
            ctx.restoreGState()
        }

        // 2. Draw click ripples & tactical locks & lightning bolts
        for b in bolts where b.points.count >= 2 {
            ctx.saveGState()
            ctx.setLineCap(.round)
            ctx.setLineJoin(.round)
            // Outer glow
            ctx.setStrokeColor(b.color.withAlphaComponent(b.life * 0.45).cgColor)
            ctx.setLineWidth(5.5)
            ctx.addLines(between: b.points)
            ctx.strokePath()
            // Bright white-cyan core
            ctx.setStrokeColor(NSColor.white.withAlphaComponent(b.life).cgColor)
            ctx.setLineWidth(1.8)
            ctx.addLines(between: b.points)
            ctx.strokePath()
            ctx.restoreGState()
        }

        for l in locks {
            let s = 12.0 + l.life * 22.0 // contracts tightly onto click point
            let arm: CGFloat = 9.0
            ctx.saveGState()
            ctx.setStrokeColor(NSColor(srgbRed: 1.0, green: 0.24, blue: 0.38, alpha: l.life).cgColor)
            ctx.setLineWidth(2.4)
            let corners: [(CGFloat, CGFloat)] = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
            for (sx, sy) in corners {
                let cx = l.x + sx * s
                let cy = l.y + sy * s
                ctx.move(to: CGPoint(x: cx - sx * arm, y: cy))
                ctx.addLine(to: CGPoint(x: cx, y: cy))
                ctx.addLine(to: CGPoint(x: cx, y: cy - sy * arm))
            }
            ctx.strokePath()
            ctx.restoreGState()
        }

        for r in ripples {
            ctx.saveGState()
            let rect = CGRect(x: r.x - r.radius, y: r.y - r.radius, width: r.radius * 2, height: r.radius * 2)
            if r.minimal {
                ctx.setStrokeColor(NSColor.white.withAlphaComponent(r.life * 0.55).cgColor)
                ctx.setLineWidth(2.6)
                ctx.strokeEllipse(in: rect)
                ctx.setStrokeColor(r.color.withAlphaComponent(r.life * 0.88).cgColor)
                ctx.setLineWidth(1.2)
                ctx.strokeEllipse(in: rect)
            } else {
                ctx.setStrokeColor(r.color.withAlphaComponent(r.life * 0.85).cgColor)
                ctx.setLineWidth(max(1.0, r.life * 3.0))
                ctx.strokeEllipse(in: rect)
            }
            ctx.restoreGState()
        }

        // 2.2 Draw minimalist 4-way tick bursts & pulse dots
        for t in minimalTicks {
            let p = 1.0 - t.life
            let r0 = 4.5 + p * 10.0
            let r1 = r0 + 6.5 * t.life + 2.0
            ctx.saveGState()
            ctx.setLineCap(.round)
            let dirs: [(CGFloat, CGFloat)] = [(1, 0), (-1, 0), (0, 1), (0, -1)]
            for (dx, dy) in dirs {
                let p0 = CGPoint(x: t.x + dx * r0, y: t.y + dy * r0)
                let p1 = CGPoint(x: t.x + dx * r1, y: t.y + dy * r1)
                ctx.setStrokeColor(NSColor.white.withAlphaComponent(t.life * 0.65).cgColor)
                ctx.setLineWidth(3.0)
                ctx.beginPath(); ctx.move(to: p0); ctx.addLine(to: p1); ctx.strokePath()
                ctx.setStrokeColor(NSColor(srgbRed: 0.10, green: 0.14, blue: 0.20, alpha: t.life * 0.92).cgColor)
                ctx.setLineWidth(1.4)
                ctx.beginPath(); ctx.move(to: p0); ctx.addLine(to: p1); ctx.strokePath()
            }
            ctx.restoreGState()
        }

        for mp in minimalPulses {
            let p = 1.0 - mp.life
            let r = 3.5 + p * 19.0
            ctx.saveGState()
            let ringRect = CGRect(x: mp.x - r, y: mp.y - r, width: r * 2, height: r * 2)
            ctx.setStrokeColor(NSColor.white.withAlphaComponent(mp.life * 0.50).cgColor)
            ctx.setLineWidth(2.4)
            ctx.strokeEllipse(in: ringRect)
            ctx.setStrokeColor(NSColor(srgbRed: 0.14, green: 0.18, blue: 0.25, alpha: mp.life * 0.85).cgColor)
            ctx.setLineWidth(1.1)
            ctx.strokeEllipse(in: ringRect)
            if mp.life > 0.45 {
                let dotAlpha = (mp.life - 0.45) / 0.55
                let dr = 3.6 * dotAlpha + 0.8
                ctx.setFillColor(NSColor.white.withAlphaComponent(dotAlpha * 0.75).cgColor)
                ctx.fillEllipse(in: CGRect(x: mp.x - dr - 1, y: mp.y - dr - 1, width: (dr + 1) * 2, height: (dr + 1) * 2))
                ctx.setFillColor(NSColor(srgbRed: 0.10, green: 0.14, blue: 0.20, alpha: dotAlpha * 0.92).cgColor)
                ctx.fillEllipse(in: CGRect(x: mp.x - dr, y: mp.y - dr, width: dr * 2, height: dr * 2))
            }
            ctx.restoreGState()
        }

        // 3. Draw particles
        for p in particles {
            switch p.kind {
            case .minimalDot:
                let r = max(0.8, p.size * p.life)
                ctx.saveGState()
                ctx.setFillColor(NSColor.white.withAlphaComponent(p.life * 0.72).cgColor)
                ctx.fillEllipse(in: CGRect(x: p.x - r - 1.0, y: p.y - r - 1.0, width: (r + 1.0) * 2, height: (r + 1.0) * 2))
                ctx.setFillColor(p.color.withAlphaComponent(p.life * 0.88).cgColor)
                ctx.fillEllipse(in: CGRect(x: p.x - r, y: p.y - r, width: r * 2, height: r * 2))
                ctx.restoreGState()
            case .star:
                drawStar(ctx: ctx, p: p)
            case .sakura:
                ctx.saveGState()
                ctx.translateBy(x: p.x, y: p.y)
                ctx.rotate(by: p.rot)
                ctx.setAlpha(p.life)
                ctx.setFillColor(p.color.cgColor)
                ctx.fillEllipse(in: CGRect(x: -p.size, y: -p.size * 0.55, width: p.size * 2, height: p.size * 1.1))
                ctx.restoreGState()
            case .bubble:
                let r = p.size
                ctx.saveGState()
                ctx.setAlpha(p.life * 0.85)
                ctx.setFillColor(p.color.withAlphaComponent(0.22).cgColor)
                ctx.setStrokeColor(p.color.withAlphaComponent(0.88).cgColor)
                ctx.setLineWidth(1.5)
                let rect = CGRect(x: p.x - r, y: p.y - r, width: r * 2, height: r * 2)
                ctx.fillEllipse(in: rect)
                ctx.strokeEllipse(in: rect)
                ctx.setFillColor(NSColor.white.withAlphaComponent(0.85).cgColor)
                ctx.fillEllipse(in: CGRect(x: p.x - r * 0.45, y: p.y + r * 0.2, width: r * 0.35, height: r * 0.35))
                ctx.restoreGState()
            case .snow:
                drawSnow(ctx: ctx, p: p)
            case .coin:
                let w = max(2.2, abs(cos(p.rot)) * p.size)
                let h = p.size
                ctx.saveGState()
                ctx.setAlpha(p.life)
                ctx.setFillColor(p.color.cgColor)
                ctx.setStrokeColor(NSColor(srgbRed: 0.78, green: 0.48, blue: 0.05, alpha: 1).cgColor)
                ctx.setLineWidth(1.6)
                let rect = CGRect(x: p.x - w, y: p.y - h, width: w * 2, height: h * 2)
                ctx.fillEllipse(in: rect)
                ctx.strokeEllipse(in: rect)
                ctx.restoreGState()
            case .spark, .ember:
                ctx.saveGState()
                ctx.setAlpha(p.life)
                ctx.setFillColor(p.color.cgColor)
                let r = p.size * p.life
                ctx.fillEllipse(in: CGRect(x: p.x - r, y: p.y - r, width: r * 2, height: r * 2))
                ctx.restoreGState()
            }
        }

        // 4. Draw pet follower
        if config.petEnabled, let img = petImage {
            let now = CGFloat(ProcessInfo.processInfo.systemUptime)
            let speed = hypot(petVX, petVY)
            let isIdle = (ProcessInfo.processInfo.systemUptime - lastMoveTime) > 1.5 && speed < 0.4
            let bob = isIdle ? sin(now * 3.8) * 2.0 : sin(now * 18.0) * min(4.0, speed * 0.5)
            let tilt = max(-0.22, min(0.22, -petVX * 0.025))
            let scaleY: CGFloat = isIdle ? (1.0 + sin(now * 3.8) * 0.035) : 1.0
            let s = config.petSize

            ctx.saveGState()
            ctx.translateBy(x: petX, y: petY + bob)
            ctx.rotate(by: tilt)
            ctx.scaleBy(x: 1.0, y: scaleY)
            img.draw(in: NSRect(x: -s / 2, y: -s / 2, width: s, height: s), from: .zero, operation: .sourceOver, fraction: 1.0)
            ctx.restoreGState()
        }

        // 5. Draw floating texts (功德+1 / Zzz)
        for t in floatTexts {
            let shadow = NSShadow()
            shadow.shadowColor = NSColor.white.withAlphaComponent(t.life * 0.9)
            shadow.shadowBlurRadius = 2.0
            let attrs: [NSAttributedString.Key: Any] = [
                .font: NSFont.boldSystemFont(ofSize: t.fontSize),
                .foregroundColor: t.color.withAlphaComponent(t.life),
                .shadow: shadow,
            ]
            NSString(string: t.text).draw(at: NSPoint(x: t.x, y: t.y), withAttributes: attrs)
        }
    }
}

final class MenuBarController: NSObject {
    let config: Config
    let statusItem: NSStatusItem
    var trailItems: [(String, NSMenuItem)] = []
    var clickItems: [(String, NSMenuItem)] = []
    let petItem = NSMenuItem(title: "🐾 跟屁虫宠物", action: #selector(togglePet), keyEquivalent: "")

    init(config: Config) {
        self.config = config
        self.statusItem = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
        super.init()
        statusItem.button?.title = "✨"

        let menu = NSMenu()
        let trails: [(String, String)] = [
            ("off", "拖尾：关闭"),
            ("hairline", "拖尾：✒️ 细线笔迹"),
            ("dots", "拖尾：⚪ 微点残影"),
            ("halo", "拖尾：🌫️ 柔雾微光"),
            ("star", "拖尾：✨ 星光"),
            ("sakura", "拖尾：🌸 樱花"),
            ("ribbon", "拖尾：🌈 彩虹流光"),
            ("bubble", "拖尾：🫧 肥皂泡"),
            ("snow", "拖尾：❄️ 飘落雪花"),
            ("coin", "拖尾：🪙 像素金币"),
            ("lightning", "拖尾：⚡ 赛博闪电"),
            ("ember", "拖尾：🔥 烈焰火星"),
            ("matrix", "拖尾：🟩 黑客代码雨"),
            ("sword", "拖尾：⚔️ 青金剑气"),
            ("ink", "拖尾：🖌️ 水墨金箔"),
            ("constellation", "拖尾：✨ 星座连线"),
        ]
        for (val, title) in trails {
            let item = NSMenuItem(title: title, action: #selector(selectTrail(_:)), keyEquivalent: "")
            item.representedObject = val
            item.target = self
            menu.addItem(item)
            trailItems.append((val, item))
        }

        menu.addItem(NSMenuItem.separator())

        let clicks: [(String, String)] = [
            ("off", "点击特效：关闭"),
            ("ring", "点击特效：⭕ 清脆细环"),
            ("ticks", "点击特效：➕ 四向短芒"),
            ("pulse", "点击特效：🔘 呼吸轻点"),
            ("stamp", "点击特效：🟥 御批盖红章"),
            ("tarot", "点击特效：🔮 塔罗六芒星阵"),
            ("firework", "点击特效：🎆 烟花"),
            ("ripple", "点击特效：💧 水波纹"),
            ("merit", "点击特效：🪵 功德+1 漂浮字"),
            ("target", "点击特效：🎯 战术锁定"),
            ("bagua", "点击特效：☯️ 金色八卦法阵"),
            ("tribulation", "点击特效：⛈️ 九天雷劫"),
        ]
        for (val, title) in clicks {
            let item = NSMenuItem(title: title, action: #selector(selectClick(_:)), keyEquivalent: "")
            item.representedObject = val
            item.target = self
            menu.addItem(item)
            clickItems.append((val, item))
        }

        menu.addItem(NSMenuItem.separator())
        petItem.target = self
        menu.addItem(petItem)

        menu.addItem(NSMenuItem.separator())
        let quitItem = NSMenuItem(title: "退出特效层", action: #selector(quitApp), keyEquivalent: "q")
        quitItem.target = self
        menu.addItem(quitItem)

        statusItem.menu = menu
        syncStates()
    }

    func syncStates() {
        for (val, item) in trailItems { item.state = (config.trail == val) ? .on : .off }
        for (val, item) in clickItems { item.state = (config.clickFx == val) ? .on : .off }
        petItem.state = config.petEnabled ? .on : .off
    }

    @objc func selectTrail(_ sender: NSMenuItem) {
        if let v = sender.representedObject as? String { config.trail = v; syncStates() }
    }
    @objc func selectClick(_ sender: NSMenuItem) {
        if let v = sender.representedObject as? String { config.clickFx = v; syncStates() }
    }
    @objc func togglePet() { config.petEnabled.toggle(); syncStates() }
    @objc func quitApp() { NSApp.terminate(nil) }
}

let config = parseArgs()
let app = NSApplication.shared
app.setActivationPolicy(.accessory)
let menuBar = MenuBarController(config: config)
_ = menuBar

// Create one click-through transparent overlay window per display (works cleanly with macOS separate Spaces)
let screens = NSScreen.screens.isEmpty
    ? [NSScreen.main].compactMap { $0 }
    : NSScreen.screens

var overlayWindows: [NSWindow] = []
var overlayViews: [FxOverlayView] = []

for screen in screens {
    let win = NSWindow(
        contentRect: screen.frame,
        styleMask: .borderless,
        backing: .buffered,
        defer: false
    )
    win.isOpaque = false
    win.backgroundColor = .clear
    win.hasShadow = false
    win.ignoresMouseEvents = true
    win.level = .screenSaver
    win.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary, .stationary]

    let view = FxOverlayView(frame: NSRect(origin: .zero, size: screen.frame.size), config: config)
    win.contentView = view
    win.orderFrontRegardless()
    overlayWindows.append(win)
    overlayViews.append(view)
}
_ = overlayWindows

let timer = Timer.scheduledTimer(withTimeInterval: 1.0 / 60.0, repeats: true) { _ in
    for view in overlayViews {
        view.step()
    }
}
RunLoop.main.add(timer, forMode: .common)

signal(SIGINT) { _ in exit(0) }
signal(SIGTERM) { _ in exit(0) }

app.run()
