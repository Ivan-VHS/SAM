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
