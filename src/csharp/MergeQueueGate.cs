using System;
using System.Collections.Generic;
using System.Linq;

namespace Sam.Policy;

public enum PrState { Draft, OpenReview, QueuedLocked, Merged, Released, Closed }
public enum RiskTier { Tier0ZeroRisk, Tier1LowRisk, Tier2MediumRisk, Tier3HighRisk }

public sealed record PullRequestContext(
    string Id,
    PrState State,
    string ConventionalTitle,
    bool ChecksPresent,
    bool CiGreen,
    int Approvals,
    int RequiredApprovals,
    bool AllThreadsResolved,
    bool HasAutoMergeIntent,
    IReadOnlyCollection<string> Labels,
    IReadOnlyCollection<string> ChangedPaths
);

public sealed record RepositoryPermissionPolicy(
    bool AutoMergeEnabled,
    bool ForcePushEnabled,
    IReadOnlyCollection<string> AllowedMergeMethods
);

public sealed record GateDecision(bool Allowed, string Reason, RiskTier Risk);

public static class MergeQueueGate
{
    private static readonly HashSet<string> BlockingLabels = new(StringComparer.OrdinalIgnoreCase)
    {
        "do-not-merge", "wip", "hold", "security-review-pending"
    };

    private static readonly string[] ValidPrefixes =
    {
        "feat", "fix", "chore", "perf", "refactor", "test", "docs", "ci", "revert"
    };

    public static RiskTier ClassifyRisk(IEnumerable<string> changedPaths)
    {
        var paths = changedPaths.ToList();
        if (paths.Any(p => p.StartsWith(".github/workflows/", StringComparison.OrdinalIgnoreCase)
                      || p.Equals(".github/CODEOWNERS", StringComparison.OrdinalIgnoreCase)
                      || p.Contains("/auth/", StringComparison.OrdinalIgnoreCase)
                      || p.Contains("/billing/", StringComparison.OrdinalIgnoreCase)))
            return RiskTier.Tier3HighRisk;

        if (paths.Any(p => p.StartsWith("packages/", StringComparison.OrdinalIgnoreCase)
                      || p.Contains("migrations/", StringComparison.OrdinalIgnoreCase)))
            return RiskTier.Tier2MediumRisk;

        if (paths.Count > 0 && paths.All(p => p.StartsWith("docs/", StringComparison.OrdinalIgnoreCase)
                                           || p.Equals(".github/renovate.json", StringComparison.OrdinalIgnoreCase)))
            return RiskTier.Tier0ZeroRisk;

        return RiskTier.Tier1LowRisk;
    }

    public static GateDecision EvaluateCanQueue(PullRequestContext pr)
    {
        var risk = ClassifyRisk(pr.ChangedPaths);
        if (pr.State != PrState.OpenReview) return new(false, "Invalid PR state", risk);
        if (!pr.ChecksPresent) return new(false, "Required checks are missing", risk);
        if (!pr.CiGreen) return new(false, "Required CI checks are not green", risk);
        if (!pr.AllThreadsResolved) return new(false, "Unresolved review threads remain", risk);

        var minApprovals = Math.Max(1, pr.RequiredApprovals);
        if (pr.Approvals < minApprovals) return new(false, $"Insufficient approvals: {pr.Approvals}/{minApprovals}", risk);
        if (!pr.HasAutoMergeIntent) return new(false, "Missing auto-merge intent", risk);
        if (pr.Labels.Any(label => BlockingLabels.Contains(label))) return new(false, "Blocked by label", risk);
        if (!HasConventionalTitle(pr.ConventionalTitle)) return new(false, "Title violates Conventional Commits", risk);

        return new(true, $"Eligible ({risk})", risk);
    }

    public static bool CanUseRepositoryPermissions(RepositoryPermissionPolicy policy, string mergeMethod)
    {
        return policy.AutoMergeEnabled
            && policy.AllowedMergeMethods.Contains(mergeMethod, StringComparer.OrdinalIgnoreCase);
    }

    public static bool HasConventionalTitle(string title)
    {
        if (string.IsNullOrWhiteSpace(title) || title != title.Trim()) return false;
        var colon = title.IndexOf(':');
        if (colon <= 0 || colon == title.Length - 1 || string.IsNullOrWhiteSpace(title[(colon + 1)..])) return false;

        var header = title[..colon];
        if (header.EndsWith('!')) header = header[..^1];
        var scopeStart = header.IndexOf('(');
        if (scopeStart >= 0)
        {
            if (!header.EndsWith(')') || scopeStart == 0 || scopeStart == header.Length - 2) return false;
            header = header[..scopeStart];
        }
        return ValidPrefixes.Contains(header, StringComparer.OrdinalIgnoreCase);
    }
}
