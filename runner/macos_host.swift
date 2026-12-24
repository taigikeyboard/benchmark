// The text field the benchmark types into on macOS, and its keyboard: one NSTextView in its own window, driven
// by runner/macos.py over stdin / stdout. Taken from taigikeyboard e2e/drivers/macos/soak_host.swift
// (e5720fb3a) and kept here on its own, so that what is measured does not move with that tool.
// One JSON line answers each command:
//
//   state                  {"text": committed, "preedit": marked text, "focused", "trusted"}
//   clear | present        empty the field | bring this app to the front and focus the field
//   current | sources      {"current": id} | {"sources": [id]}: the enabled keyboard input sources
//   select <id> [probe]    {"current": id}; with `probe`, once a probe key composes there
//   permit                 {"app": path}: macOS asks the person to allow that app to press keys, and lists it
//   key <c or name>        press one US key; upper case and names in `names` below
//
// Keys go to the HID tap, so they reach the input method like a hardware keyboard's (the program running this
// needs the Accessibility permission). A key is refused unless this app is frontmost with the field focused.
import AppKit
import Carbon

let keyCodes: [String: CGKeyCode] = [
    "a": 0, "s": 1, "d": 2, "f": 3, "h": 4, "g": 5, "z": 6, "x": 7, "c": 8, "v": 9, "b": 11, "q": 12,
    "w": 13, "e": 14, "r": 15, "y": 16, "t": 17, "1": 18, "2": 19, "3": 20, "4": 21, "6": 22, "5": 23,
    "9": 25, "7": 26, "-": 27, "8": 28, "0": 29, "o": 31, "u": 32, "i": 34, "p": 35, "l": 37, "j": 38,
    "k": 40, "n": 45, "m": 46, "enter": 36, "space": 49, "escape": 53,
]
// An input method attaches to the field a moment after it is selected; keys before that arrive as plain letters.
let attachTimeout: TimeInterval = 10

/// The app whose Accessibility permission counts for this process: the terminal, or a server behind it. The
/// call is the one macOS itself decides by; it is not in the SDK, hence the lookup by name.
func responsibleApp() -> String {
    typealias Responsible = @convention(c) (pid_t) -> pid_t
    guard let symbol = dlsym(UnsafeMutableRawPointer(bitPattern: -2), "responsibility_get_pid_responsible_for_pid") else { return "" }
    var path = [CChar](repeating: 0, count: 4096)
    guard proc_pidpath(unsafeBitCast(symbol, to: Responsible.self)(getpid()), &path, UInt32(path.count)) > 0 else { return "" }
    let full = String(cString: path)
    return full.range(of: ".app/", options: .backwards).map { String(full[..<$0.lowerBound]) + ".app" } ?? full
}

final class Host: NSObject {
    let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 900, height: 60),
                          styleMask: [.titled], backing: .buffered, defer: false)
    let field = NSTextView(frame: NSRect(x: 0, y: 0, width: 900, height: 60))

    override init() {
        super.init()
        window.title = "ime-benchmark"
        field.font = NSFont.systemFont(ofSize: 18)
        // The field must show what the input method sent, nothing the system made of it (`--` to a dash).
        field.isAutomaticDashSubstitutionEnabled = false
        field.isAutomaticQuoteSubstitutionEnabled = false
        field.isAutomaticTextReplacementEnabled = false
        field.isAutomaticSpellingCorrectionEnabled = false
        field.isAutomaticTextCompletionEnabled = false
        field.isContinuousSpellCheckingEnabled = false
        field.inlinePredictionType = .no
        window.contentView = field
        window.center()
        present()
    }

    func present() {
        NSApp.activate(ignoringOtherApps: true)
        window.makeKeyAndOrderFront(nil)
        window.makeFirstResponder(field)
    }

    var focused: Bool {
        NSApp.isActive && window.isKeyWindow && window.firstResponder === field
            && NSWorkspace.shared.frontmostApplication?.processIdentifier == getpid()
    }

    func state() -> [String: Any] {
        let text = field.string as NSString
        let marked = field.hasMarkedText() ? field.markedRange() : NSRange(location: NSNotFound, length: 0)
        let composing = marked.location != NSNotFound
        return ["text": composing ? text.replacingCharacters(in: marked, with: "") : text as String,
                "preedit": composing ? text.substring(with: marked) : "",
                "focused": focused, "trusted": AXIsProcessTrusted()]
    }

    func clear() {
        field.inputContext?.discardMarkedText()
        field.string = ""
    }

    func press(_ name: String) -> [String: Any] {
        guard focused else { return ["error": "the benchmark's window lost the keyboard focus"] }
        guard let code = keyCodes[name.lowercased()] else { return ["error": "no key \(name)"] }
        for down in [true, false] {
            guard let event = CGEvent(keyboardEventSource: nil, virtualKey: code, keyDown: down) else {
                return ["error": "could not create the key event"]
            }
            event.flags = name.count == 1 && name != name.lowercased() ? .maskShift : []
            event.post(tap: .cghidEventTap)
            if down { usleep(5_000) }
        }
        return ["ok": true]
    }

    func id(of source: TISInputSource) -> String? {
        guard let pointer = TISGetInputSourceProperty(source, kTISPropertyInputSourceID) else { return nil }
        return Unmanaged<CFString>.fromOpaque(pointer).takeUnretainedValue() as String
    }

    func sources(_ filter: [String: Any]) -> [TISInputSource] {
        TISCreateInputSourceList(filter as CFDictionary, false)?.takeRetainedValue() as? [TISInputSource] ?? []
    }

    func current() -> String { id(of: TISCopyCurrentKeyboardInputSource().takeRetainedValue()) ?? "" }

    func run(_ line: String) -> [String: Any] {
        let parts = line.split(separator: " ").map(String.init)
        switch parts.first ?? "" {
        case "state": return state()
        case "clear": clear(); return ["ok": true]
        case "present": present(); return ["ok": true]
        case "permit":
            AXIsProcessTrustedWithOptions(["AXTrustedCheckOptionPrompt": true] as CFDictionary)
            return ["app": responsibleApp()]
        case "current": return ["current": current()]
        case "sources":
            return ["sources": sources([kTISPropertyInputSourceIsSelectCapable as String: true,
                                        kTISPropertyInputSourceCategory as String: kTISCategoryKeyboardInputSource as String])
                .compactMap(id)]
        case "key" where parts.count == 2: return press(parts[1])
        default: return ["error": "unknown command \(line)"]
        }
    }
}

/// Runs on the reader thread, so that the waits never block the main run loop.
func select(_ wanted: String, probe: Bool) -> [String: Any] {
    var found = false, current = ""
    DispatchQueue.main.sync {
        if let source = host.sources([kTISPropertyInputSourceID as String: wanted]).first {
            found = true
            TISSelectInputSource(source)
        }
    }
    guard found else { return ["error": "\(wanted) is not an enabled input source"] }
    let deadline = Date().addingTimeInterval(attachTimeout)
    repeat {
        usleep(50_000)
        DispatchQueue.main.sync { current = host.current() }
    } while current != wanted && Date() < deadline
    guard probe, current == wanted else { return ["current": current] }
    var attached = false, refused: [String: Any] = [:]
    while !attached && refused["error"] == nil && Date() < deadline {
        DispatchQueue.main.sync { refused = host.press("a") }
        usleep(150_000)
        DispatchQueue.main.sync {
            attached = host.field.hasMarkedText()
            if attached { _ = host.press("escape") }
        }
        usleep(100_000)
        DispatchQueue.main.sync { host.clear() }
    }
    if refused["error"] != nil { return refused }
    return attached ? ["current": current] : ["error": "\(wanted) never composed a probe key"]
}

let app = NSApplication.shared
app.setActivationPolicy(.regular)
let host = Host()
DispatchQueue.global().async {
    while let line = readLine() {
        var answer: [String: Any] = [:]
        if line.hasPrefix("select ") {
            let parts = line.split(separator: " ").map(String.init)
            answer = select(parts[1], probe: parts.contains("probe"))
        } else {
            DispatchQueue.main.sync { answer = host.run(line) }
        }
        let data = (try? JSONSerialization.data(withJSONObject: answer)) ?? Data("{}".utf8)
        FileHandle.standardOutput.write(data + Data("\n".utf8))
    }
    exit(0)
}
app.run()
