namespace Ecosystem.Contracts;

public sealed record RunReport(
    string Repo,
    string Account,
    string GameId,
    string Seed,
    GamePhase Phase,
    int LoopIndex,
    int Score,
    int Combo,
    double FuelOrTimer,
    double P95FrameMs,
    double P99FrameMs,
    string TaskName,
    string Author,
    DateTimeOffset TimestampUtc
);
