import Foundation

public struct RepositoryPolicy {
    public let autoMergeEnabled: Bool
    public let forcePushEnabled: Bool
    public let allowedMergeMethods: Set<String>

    public init(
        autoMergeEnabled: Bool = true,
        forcePushEnabled: Bool = true,
        allowedMergeMethods: Set<String> = ["squash", "merge", "rebase"]
    ) {
        self.autoMergeEnabled = autoMergeEnabled
        self.forcePushEnabled = forcePushEnabled
        self.allowedMergeMethods = allowedMergeMethods
    }
}

public struct PullRequestEvidence {
    public let isOpen: Bool
    public let isDraft: Bool
    public let checksPresent: Bool
    public let checksGreen: Bool
    public let approvals: Int
    public let requiredApprovals: Int
    public let threadsResolved: Bool
    public let hasAutoMergeIntent: Bool
    public let hasBlockingLabel: Bool
    public let title: String
}

public struct GateResult {
    public let allowed: Bool
    public let reason: String
}

public enum RiskAndPolicyEvaluator {
    public static func evaluate(_ evidence: PullRequestEvidence) -> GateResult {
        if !evidence.isOpen { return GateResult(allowed: false, reason: "not_open") }
        if evidence.isDraft { return GateResult(allowed: false, reason: "draft") }
        if !evidence.checksPresent { return GateResult(allowed: false, reason: "missing_checks") }
        if !evidence.checksGreen { return GateResult(allowed: false, reason: "checks_not_green") }
        if !evidence.threadsResolved { return GateResult(allowed: false, reason: "threads_unresolved") }
        if evidence.approvals < max(1, evidence.requiredApprovals) {
            return GateResult(allowed: false, reason: "approval_required")
        }
        if !evidence.hasAutoMergeIntent { return GateResult(allowed: false, reason: "missing_intent") }
        if evidence.hasBlockingLabel { return GateResult(allowed: false, reason: "blocking_label") }
        if !isConventionalTitle(evidence.title) { return GateResult(allowed: false, reason: "invalid_title") }
        return GateResult(allowed: true, reason: "eligible")
    }

    public static func allowsMergeMethod(_ method: String, policy: RepositoryPolicy) -> Bool {
        policy.autoMergeEnabled && policy.allowedMergeMethods.contains(method.lowercased())
    }

    private static func isConventionalTitle(_ title: String) -> Bool {
        guard let colon = title.firstIndex(of: ":") else { return false }
        let header = String(title[..<colon]).trimmingCharacters(in: .whitespaces)
        let description = title[title.index(after: colon)...].trimmingCharacters(in: .whitespaces)
        guard !description.isEmpty else { return false }
        let kinds = ["feat", "fix", "chore", "perf", "refactor", "test", "docs", "ci", "revert"]
        let cleaned = header.hasSuffix("!") ? String(header.dropLast()) : header
        let kind = cleaned.split(separator: "(", maxSplits: 1).first.map(String.init) ?? cleaned
        return kinds.contains(kind)
    }
}

#if SAM_CONTRACT_TESTS
@main
enum SAMSwiftContractProbe {
    static func main() {
        let evidence = PullRequestEvidence(
            isOpen: true, isDraft: false, checksPresent: true, checksGreen: true,
            approvals: 1, requiredApprovals: 1, threadsResolved: true,
            hasAutoMergeIntent: true, hasBlockingLabel: false,
            title: "feat(queue): permit verified auto-merge"
        )
        precondition(RiskAndPolicyEvaluator.evaluate(evidence).allowed)
        precondition(!RiskAndPolicyEvaluator.evaluate(
            PullRequestEvidence(
                isOpen: true, isDraft: false, checksPresent: true, checksGreen: false,
                approvals: 1, requiredApprovals: 1, threadsResolved: true,
                hasAutoMergeIntent: true, hasBlockingLabel: false, title: evidence.title
            )
        ).allowed)
        let policy = RepositoryPolicy()
        precondition(policy.forcePushEnabled)
        precondition(RiskAndPolicyEvaluator.allowsMergeMethod("squash", policy: policy))
        do {
            try ResourceSafetyProbe.run()
        } catch {
            fatalError("resource safety probe failed: \(error)")
        }
        print("SAM_SWIFT_CONTRACT:PASS")
    }
}
#endif
