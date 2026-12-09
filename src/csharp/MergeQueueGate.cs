using System;
using System.Collections.Generic;
using System.Linq;

namespace Dak.AutoMerge.v10;

public enum PrState { Draft, OpenReview, QueuedLocked, Merged, Released, Closed }
public enum RiskTier { Tier0ZeroRisk, Tier1LowRisk, Tier2MediumRisk, Tier3HighRisk }

public sealed record PullRequestContext(
    string Id,
    PrState State,
    string ConventionalTitle,
    bool CiGreen,
    int Approvals,
    int RequiredApprovals,
    bool AllThreadsResolved,
    bool HasAutoMergeIntent,
    IReadOnlyCollection<string> Labels,
    IReadOnlyCollection<string> ChangedPaths
);

public static class MergeQueueGate
{
    private static readonly HashSet<string> BlockingLabels = new(StringComparer.OrdinalIgnoreCase)
    {
        "do-not-merge", "wip", "hold", "breaking-unapproved", "security-review-pending"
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
        {
            return RiskTier.Tier3HighRisk;
        }
        if (paths.Any(p => p.StartsWith("packages/", StringComparison.OrdinalIgnoreCase)
                      || p.Contains("migrations/", StringComparison.OrdinalIgnoreCase)))
        {
            return RiskTier.Tier2MediumRisk;
        }
        if (paths.Count > 0 && paths.All(p => p.StartsWith("docs/", StringComparison.OrdinalIgnoreCase)
                                           || p.Equals(".github/renovate.json", StringComparison.OrdinalIgnoreCase)))
        {
            return RiskTier.Tier0ZeroRisk;
        }
        return RiskTier.Tier1LowRisk;
    }

    public static (bool Allowed, string Reason) EvaluateCanQueue(PullRequestContext pr)
    {
        if (pr.State != PrState.OpenReview) return (false, $"Invalid state: {pr.State}");
        if (!pr.CiGreen) return (false, "Required CI checks are not green");
        if (!pr.AllThreadsResolved) return (false, "Unresolved review threads remain");

        var tier = ClassifyRisk(pr.ChangedPaths);
        var minApprovals = tier == RiskTier.Tier0ZeroRisk ? 0 : Math.Max(1, pr.RequiredApprovals);
        if (pr.Approvals < minApprovals) return (false, $"Insufficient approvals: {pr.Approvals}/{minApprovals}");
        if (!pr.HasAutoMergeIntent) return (false, "Missing automerge intent");
        if (pr.Labels.Any(l => BlockingLabels.Contains(l))) return (false, "Blocked by label");

        var validTitle = ValidPrefixes.Any(p =>
            pr.ConventionalTitle.StartsWith(p + ":", StringComparison.OrdinalIgnoreCase) ||
            pr.ConventionalTitle.StartsWith(p + "(", StringComparison.OrdinalIgnoreCase));
        if (!validTitle) return (false, "Title violates Conventional Commits");

        return (true, $"OK ({tier})");
    }
}
