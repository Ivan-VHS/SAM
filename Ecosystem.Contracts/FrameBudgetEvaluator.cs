namespace Ecosystem.Contracts;

public sealed record FrameBudget(
    string Seed,
    double MaxP95FrameMs,
    double MaxP99FrameMs
);

public enum ProfileHealth
{
    Healthy,
    Degraded,
    IncomparableSeed
}

public readonly record struct ProfileEvaluation(ProfileHealth Health, string Reason);

public static class FrameBudgetEvaluator
{
    public static ProfileEvaluation Evaluate(RunReport report, FrameBudget budget)
    {
        RunReportValidator.Validate(report);
        ArgumentNullException.ThrowIfNull(budget);

        if (string.IsNullOrWhiteSpace(budget.Seed))
            throw new ArgumentException("A baseline seed is required.", nameof(budget));

        RequireLimit(budget.MaxP95FrameMs, nameof(budget.MaxP95FrameMs));
        RequireLimit(budget.MaxP99FrameMs, nameof(budget.MaxP99FrameMs));

        if (!string.Equals(report.Seed, budget.Seed, StringComparison.Ordinal))
            return new(ProfileHealth.IncomparableSeed, "The run seed does not match the baseline seed.");

        var p95Exceeded = report.P95FrameMs > budget.MaxP95FrameMs;
        var p99Exceeded = report.P99FrameMs > budget.MaxP99FrameMs;

        if (p95Exceeded || p99Exceeded)
        {
            var exceeded = new List<string>(2);
            if (p95Exceeded) exceeded.Add("P95");
            if (p99Exceeded) exceeded.Add("P99");
            return new(ProfileHealth.Degraded, $"Frame budget exceeded: {string.Join(" and ", exceeded)}.");
        }

        return new(ProfileHealth.Healthy, "The run is within the configured frame budget.");
    }

    private static void RequireLimit(double value, string parameterName)
    {
        if (!double.IsFinite(value) || value <= 0)
            throw new ArgumentOutOfRangeException(parameterName, "The frame-time limit must be finite and positive.");
    }
}
