using System;

namespace Ecosystem.Contracts;

public readonly record struct FrameInput(
    uint Kind,
    ulong Sequence,
    ulong CapturedMonotonicNs,
    ulong DeviceId,
    uint Code,
    int ValueX,
    int ValueY
);

public enum GamePhase
{
    LoopA,
    Fever,
    LoopB
}

public readonly record struct LoopModifiers(
    float SpeedScale,
    float WindowScale,
    bool InvertPolarity,
    bool ReverseDirection,
    bool BlindPulse
);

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
