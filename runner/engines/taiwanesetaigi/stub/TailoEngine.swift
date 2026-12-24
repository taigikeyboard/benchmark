// The part of TaiwaneseTaigi 1.7.0's TailoEngine that main.swift calls, declared by hand from its symbols: the
// framework ships without a module. Only the names are used; the code comes from the installed framework.
public enum CompositionMode: Int {
    case hant, tailo
    public init?(rawValue: Int) { fatalError() }
    public var rawValue: Int { fatalError() }
}

public final class TaigiCandidateModel {
    init() {}
    public var text: String { fatalError() }
}

public final class TaigiEngineService {
    init() {}
    public static let shared = TaigiEngineService()
    public func getEngineVersion() -> String { fatalError() }
    public func insertText(_ text: String) { fatalError() }
    public func clearLine() { fatalError() }
    public func setCompositionMode(_ mode: CompositionMode) { fatalError() }
    public func setEnableAutoSpace(_ on: Bool) { fatalError() }
    public func setEnableIslandDoctrine(_ on: Bool) { fatalError() }
    public func doneNailing() -> Bool { fatalError() }
    public func getCandidateCountAtNailPos() -> Int { fatalError() }
    public func getCandidatesAtNailPos(startIndex: Int, count: Int, completion: @escaping ([TaigiCandidateModel]?) -> ()) { fatalError() }
    public func getConfirmedCandidates(completion: @escaping ([TaigiCandidateModel]?) -> ()) { fatalError() }
}
