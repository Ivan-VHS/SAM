import Foundation

public struct HardenedRuleset {
    public let requireSignatures: Bool = true
    public let blockDeletion: Bool = true
    public let blockNonFastForward: Bool = true
    public let maxEntriesToMerge: Int = 5
}
