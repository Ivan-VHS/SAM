namespace Ecosystem.Contracts;

public static class RunReportValidator
{
    public static void Validate(RunReport report)
    {
        ArgumentNullException.ThrowIfNull(report);

        RequireText(report.Repo, nameof(report.Repo));
        RequireText(report.Account, nameof(report.Account));
        RequireText(report.GameId, nameof(report.GameId));
        if (report.GameId.Length != 2
            || !char.IsAsciiDigit(report.GameId[0])
            || !char.IsAsciiDigit(report.GameId[1]))
            throw new ArgumentException("GameId must contain exactly two ASCII digits.", nameof(report.GameId));

        RequireText(report.Seed, nameof(report.Seed));
        RequireText(report.TaskName, nameof(report.TaskName));
        RequireText(report.Author, nameof(report.Author));

        if (!Enum.IsDefined(typeof(GamePhase), report.Phase))
            throw new ArgumentOutOfRangeException(nameof(report.Phase));

        if (report.LoopIndex < 0)
            throw new ArgumentOutOfRangeException(nameof(report.LoopIndex));

        if (report.Combo < 0)
            throw new ArgumentOutOfRangeException(nameof(report.Combo));

        RequireFiniteNonNegative(report.FuelOrTimer, nameof(report.FuelOrTimer));
        RequireFiniteNonNegative(report.P95FrameMs, nameof(report.P95FrameMs));
        RequireFiniteNonNegative(report.P99FrameMs, nameof(report.P99FrameMs));

        if (report.P99FrameMs < report.P95FrameMs)
            throw new ArgumentException("P99FrameMs cannot be lower than P95FrameMs.", nameof(report));

        if (report.TimestampUtc.Offset != TimeSpan.Zero)
            throw new ArgumentException("TimestampUtc must use the UTC offset.", nameof(report.TimestampUtc));
    }

    private static void RequireText(string value, string parameterName)
    {
        if (string.IsNullOrWhiteSpace(value))
            throw new ArgumentException("The value must contain non-whitespace text.", parameterName);
    }

    private static void RequireFiniteNonNegative(double value, string parameterName)
    {
        if (!double.IsFinite(value) || value < 0)
            throw new ArgumentOutOfRangeException(parameterName, "The value must be finite and non-negative.");
    }
}
