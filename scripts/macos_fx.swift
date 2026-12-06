import AppKit
import Foundation

// Usage: macos_fx_bin [--trail off|star|sakura] [--pet-image PATH] [--pet-size 52] [--pet] [--firework]

class Config {
    var trail: String = "off"
    var petEnabled: Bool = false
    var petImagePath: String? = nil
    var petSize: CGFloat = 52
    var fireworkEnabled: Bool = false
}

func parseArgs() -> Config {
    let cfg = Config()
    let args = CommandLine.arguments
    var i = 1
    while i < args.count {
        switch args[i] {
        case "--trail":
            if i + 1 < args.count { cfg.trail = args[i + 1].lowercased(); i += 1 }
        case "--pet-image":
            if i + 1 < args.count { cfg.petImagePath = args[i + 1]; i += 1 }
        case "--pet-size":
            if i + 1 < args.count, let v = Double(args[i + 1]) { cfg.petSize = CGFloat(v); i += 1 }
        case "--pet":
            cfg.petEnabled = true
        case "--no-pet":
            cfg.petEnabled = false
        case "--firework":
            cfg.fireworkEnabled = true
        case "--no-firework":
            cfg.fireworkEnabled = false
        default:
            break
        }
        i += 1
    }
    return cfg
}

enum ParticleKind {
    case star
    case sakura
    case spark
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

struct ZzzBubble {
    var x: CGFloat
    var y: CGFloat
    var life: CGFloat
}

final class FxOverlayView: NSView {
    let config: Config
    var petImage: NSImage?
    var particles: [Particle] = []
    var zzzList: [ZzzBubble] = []

    var mousePos: NSPoint = NSEvent.mouseLocation
    var lastSpawnPos: NSPoint = NSEvent.mouseLocation
    var lastMoveTime: TimeInterval = ProcessInfo.processInfo.systemUptime
    var prevButtons: Int = 0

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
    let fwColors: [NSColor] = [
        NSColor(srgbRed: 1.0, green: 0.36, blue: 0.54, alpha: 1),
        NSColor(srgbRed: 1.0, green: 0.82, blue: 0.40, alpha: 1),
        NSColor(srgbRed: 0.30, green: 0.79, blue: 0.94, alpha: 1),
        NSColor(srgbRed: 0.66, green: 0.90, blue: 0.81, alpha: 1),
        NSColor(srgbRed: 0.78, green: 0.49, blue: 1.0, alpha: 1),
        NSColor(srgbRed: 1.0, green: 0.62, blue: 0.11, alpha: 1),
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
        guard config.trail != "off" else { return }
        let isSakura = (config.trail == "sakura")
        let count = isSakura ? 1 : 2
        for _ in 0..<count {
            let color = (isSakura ? sakuraColors : starColors).randomElement()!
            particles.append(Particle(
                kind: isSakura ? .sakura : .star,
                x: p.x + CGFloat.random(in: -5...5),
                y: p.y + CGFloat.random(in: -5...5),
                vx: CGFloat.random(in: isSakura ? -1.3...1.3 : -1.0...1.0),
                vy: isSakura ? CGFloat.random(in: -1.6 ... -0.5) : CGFloat.random(in: -0.9...1.2),
                size: isSakura ? CGFloat.random(in: 5...9) : CGFloat.random(in: 3.5...7.5),
                rot: CGFloat.random(in: 0...(CGFloat.pi * 2)),
                vrot: CGFloat.random(in: -0.14...0.14),
                life: 1.0,
                decay: isSakura ? 0.015 : 0.028,
                color: color
            ))
        }
    }

    func spawnFirework(at p: NSPoint) {
        guard config.fireworkEnabled else { return }
        let n = 22
        for i in 0..<n {
            let angle = (CGFloat.pi * 2.0 * CGFloat(i)) / CGFloat(n) + CGFloat.random(in: -0.2...0.2)
            let speed = CGFloat.random(in: 2.2...6.2)
            particles.append(Particle(
                kind: .spark,
                x: p.x,
                y: p.y,
                vx: cos(angle) * speed,
                vy: sin(angle) * speed,
                size: CGFloat.random(in: 2.6...5.4),
                rot: 0,
                vrot: 0,
                life: 1.0,
                decay: CGFloat.random(in: 0.020...0.034),
                color: fwColors.randomElement()!
            ))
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
        }

        if hypot(localMouse.x - lastSpawnPos.x, localMouse.y - lastSpawnPos.y) >= 8.0 {
            spawnTrail(at: localMouse)
            lastSpawnPos = localMouse
        }

        let buttons = NSEvent.pressedMouseButtons
        if buttons != 0 && prevButtons == 0 {
            spawnFirework(at: localMouse)
        }
        prevButtons = buttons

        // Update particles
        var nextParticles: [Particle] = []
        nextParticles.reserveCapacity(particles.count)
        for var p in particles {
            p.x += p.vx
            p.y += p.vy
            p.rot += p.vrot
            if p.kind == .spark {
                p.vx *= 0.94
                p.vy = p.vy * 0.94 - 0.11 // macOS y-axis points up
            } else if p.kind == .sakura {
                p.vx += sin(CGFloat(now) * 4.5 + p.rot) * 0.03
            }
            p.life -= p.decay
            if p.life > 0 {
                nextParticles.append(p)
            }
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
                zzzList.append(ZzzBubble(x: petX + 18, y: petY + 22, life: 1.0))
            }
        }

        // Update Zzz bubbles
        zzzList = zzzList.compactMap { z in
            var nz = z
            nz.y += 0.55
            nz.x += 0.22
            nz.life -= 0.013
            return nz.life > 0 ? nz : nil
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

    private func drawPetal(ctx: CGContext, p: Particle) {
        ctx.saveGState()
        ctx.translateBy(x: p.x, y: p.y)
        ctx.rotate(by: p.rot)
        ctx.setAlpha(p.life)
        ctx.setFillColor(p.color.cgColor)
        ctx.fillEllipse(in: CGRect(x: -p.size, y: -p.size * 0.55, width: p.size * 2, height: p.size * 1.1))
        ctx.restoreGState()
    }

    override func draw(_ dirtyRect: NSRect) {
        guard let ctx = NSGraphicsContext.current?.cgContext else { return }
        ctx.clear(dirtyRect)

        // Draw particles
        for p in particles {
            switch p.kind {
            case .star:
                drawStar(ctx: ctx, p: p)
            case .sakura:
                drawPetal(ctx: ctx, p: p)
            case .spark:
                ctx.saveGState()
                ctx.setAlpha(p.life)
                ctx.setFillColor(p.color.cgColor)
                let r = p.size * p.life
                ctx.fillEllipse(in: CGRect(x: p.x - r, y: p.y - r, width: r * 2, height: r * 2))
                ctx.restoreGState()
            }
        }

        // Draw pet follower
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

        // Draw Zzz bubbles
        for z in zzzList {
            let attrs: [NSAttributedString.Key: Any] = [
                .font: NSFont.boldSystemFont(ofSize: 13),
                .foregroundColor: NSColor(srgbRed: 1.0, green: 0.42, blue: 0.62, alpha: z.life),
            ]
            NSString(string: "z").draw(at: NSPoint(x: z.x, y: z.y), withAttributes: attrs)
        }
    }
}

final class MenuBarController: NSObject {
    let config: Config
    let statusItem: NSStatusItem
    let trailOffItem = NSMenuItem(title: "拖尾：关闭", action: #selector(setTrailOff), keyEquivalent: "")
    let trailStarItem = NSMenuItem(title: "拖尾：✨ 星光", action: #selector(setTrailStar), keyEquivalent: "")
    let trailSakuraItem = NSMenuItem(title: "拖尾：🌸 樱花", action: #selector(setTrailSakura), keyEquivalent: "")
    let petItem = NSMenuItem(title: "🐾 跟屁虫宠物", action: #selector(togglePet), keyEquivalent: "")
    let fwItem = NSMenuItem(title: "🎆 点击烟花", action: #selector(toggleFirework), keyEquivalent: "")

    init(config: Config) {
        self.config = config
        self.statusItem = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
        super.init()
        statusItem.button?.title = "✨"

        let menu = NSMenu()
        for item in [trailOffItem, trailStarItem, trailSakuraItem, petItem, fwItem] {
            item.target = self
        }
        menu.addItem(trailOffItem)
        menu.addItem(trailStarItem)
        menu.addItem(trailSakuraItem)
        menu.addItem(NSMenuItem.separator())
        menu.addItem(petItem)
        menu.addItem(fwItem)
        menu.addItem(NSMenuItem.separator())
        let quitItem = NSMenuItem(title: "退出特效层", action: #selector(quitApp), keyEquivalent: "q")
        quitItem.target = self
        menu.addItem(quitItem)
        statusItem.menu = menu
        syncStates()
    }

    func syncStates() {
        trailOffItem.state = (config.trail == "off") ? .on : .off
        trailStarItem.state = (config.trail == "star") ? .on : .off
        trailSakuraItem.state = (config.trail == "sakura") ? .on : .off
        petItem.state = config.petEnabled ? .on : .off
        fwItem.state = config.fireworkEnabled ? .on : .off
    }

    @objc func setTrailOff() { config.trail = "off"; syncStates() }
    @objc func setTrailStar() { config.trail = "star"; syncStates() }
    @objc func setTrailSakura() { config.trail = "sakura"; syncStates() }
    @objc func togglePet() { config.petEnabled.toggle(); syncStates() }
    @objc func toggleFirework() { config.fireworkEnabled.toggle(); syncStates() }
    @objc func quitApp() { NSApp.terminate(nil) }
}

let config = parseArgs()
let app = NSApplication.shared
app.setActivationPolicy(.accessory) // No dock icon
let menuBar = MenuBarController(config: config)
_ = menuBar

// Span the union of all connected screens
var unionFrame = NSRect.zero
for screen in NSScreen.screens {
    unionFrame = unionFrame.union(screen.frame)
}
if unionFrame.isEmpty {
    unionFrame = NSScreen.main?.frame ?? NSRect(x: 0, y: 0, width: 1440, height: 900)
}

let window = NSWindow(
    contentRect: unionFrame,
    styleMask: .borderless,
    backing: .buffered,
    defer: false
)
window.isOpaque = false
window.backgroundColor = .clear
window.hasShadow = false
window.ignoresMouseEvents = true
window.level = .screenSaver
window.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary, .stationary]

let fxView = FxOverlayView(frame: NSRect(origin: .zero, size: unionFrame.size), config: config)
window.contentView = fxView
window.orderFrontRegardless()

let timer = Timer.scheduledTimer(withTimeInterval: 1.0 / 60.0, repeats: true) { _ in
    fxView.step()
}
RunLoop.main.add(timer, forMode: .common)

signal(SIGINT) { _ in exit(0) }
signal(SIGTERM) { _ in exit(0) }

app.run()
