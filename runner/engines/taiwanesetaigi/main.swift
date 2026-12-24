// Types sentences into the engine of the Ministry of Education's TaiwaneseTaigi: the same program, seen from outside,
// as ../taigikeyboard/src/main.rs. One argument, JSON: {"tailo": Bool, "autoSpace": Bool, "islandDoctrine": Bool}.
// Its learning file follows CFFIXED_USER_HOME, which runner/engine.py points at an empty folder.
import Foundation
import TailoEngine

struct Settings: Decodable { let tailo, autoSpace, islandDoctrine: Bool }
struct Ready: Encodable { let ready = true; let engine: String }
struct Answer: Encodable { let output, left, shown: String; let presses: Int; let key_us: [Double] }

func say(_ value: some Encodable) {
    FileHandle.standardOutput.write(try! JSONEncoder().encode(value) + Data("\n".utf8))
}

let settings = try! JSONDecoder().decode(Settings.self, from: Data(CommandLine.arguments[1].utf8))
let engine = TaigiEngineService.shared
engine.setCompositionMode(settings.tailo ? .tailo : .hant)
engine.setEnableAutoSpace(settings.autoSpace)
engine.setEnableIslandDoctrine(settings.islandDoctrine)

/// What its window shows while composing, and what Return writes.
func composed() -> String {
    var text = ""
    engine.getConfirmedCandidates { text = ($0 ?? []).map(\.text).joined() }
    return text
}

struct Candidates: Encodable { let candidates: [String] }

say(Ready(engine: engine.getEngineVersion()))
while let keys = readLine() {
    engine.clearLine()
    // A line that starts with `?` asks for the candidates of its keys, what Return would write first; nothing is confirmed.
    if keys.hasPrefix("?") {
        for key in keys.dropFirst() { engine.insertText(String(key)) }
        var texts = [composed()]
        engine.getCandidatesAtNailPos(startIndex: 0, count: engine.getCandidateCountAtNailPos()) { texts += ($0 ?? []).map(\.text) }
        say(Candidates(candidates: texts))
        continue
    }
    var times: [Double] = [], shown = ""
    for key in keys {
        let start = DispatchTime.now().uptimeNanoseconds
        engine.insertText(String(key))
        shown = composed()
        times.append(Double(DispatchTime.now().uptimeNanoseconds - start) / 1000)
    }
    _ = engine.doneNailing()
    say(Answer(output: shown, left: "", shown: shown, presses: 1, key_us: times))
}
