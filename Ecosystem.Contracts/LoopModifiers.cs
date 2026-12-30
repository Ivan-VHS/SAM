namespace Ecosystem.Contracts;

public readonly record struct LoopModifiers(
    float SpeedScale,
    float WindowScale,
    bool InvertPolarity,
    bool ReverseDirection,
    bool BlindPulse
);
