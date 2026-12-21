using Ecosystem.Contracts;

using System.Runtime.InteropServices;

namespace Ecosystem.Contracts.Interop;

[StructLayout(LayoutKind.Sequential, Pack = 4)]
public struct NativeLoopModifiersV1
{
    public float SpeedScale;
    public float WindowScale;
    public byte InvertPolarity;
    public byte ReverseDirection;
    public byte BlindPulse;
    public byte Reserved;

    public static NativeLoopModifiersV1 FromManaged(LoopModifiers value)
    {
        if (!float.IsFinite(value.SpeedScale) || value.SpeedScale <= 0)
            throw new ArgumentOutOfRangeException(nameof(value), "SpeedScale must be finite and positive.");

        if (!float.IsFinite(value.WindowScale) || value.WindowScale <= 0)
            throw new ArgumentOutOfRangeException(nameof(value), "WindowScale must be finite and positive.");

        return new NativeLoopModifiersV1
        {
            SpeedScale = value.SpeedScale,
            WindowScale = value.WindowScale,
            InvertPolarity = value.InvertPolarity ? (byte)1 : (byte)0,
            ReverseDirection = value.ReverseDirection ? (byte)1 : (byte)0,
            BlindPulse = value.BlindPulse ? (byte)1 : (byte)0,
            Reserved = 0
        };
    }

    public readonly LoopModifiers ToManaged()
    {
        if (InvertPolarity > 1 || ReverseDirection > 1 || BlindPulse > 1 || Reserved != 0)
            throw new InvalidDataException("Native loop modifiers contain invalid flag or reserved bytes.");

        if (!float.IsFinite(SpeedScale) || SpeedScale <= 0
            || !float.IsFinite(WindowScale) || WindowScale <= 0)
            throw new InvalidDataException("Native loop modifiers contain invalid scale values.");

        return new LoopModifiers(
            SpeedScale,
            WindowScale,
            InvertPolarity != 0,
            ReverseDirection != 0,
            BlindPulse != 0
        );
    }
}

public static class LoopModifiersInterop
{
    public static int Size => Marshal.SizeOf<NativeLoopModifiersV1>();

    public static void Write(LoopModifiers value, Span<byte> destination)
    {
        if (destination.Length < Size)
            throw new ArgumentException("The destination buffer is too small.", nameof(destination));

        var native = NativeLoopModifiersV1.FromManaged(value);
        MemoryMarshal.Write(destination, in native);
    }

    public static LoopModifiers Read(ReadOnlySpan<byte> source)
    {
        if (source.Length < Size)
            throw new ArgumentException("The source buffer is too small.", nameof(source));

        return MemoryMarshal.Read<NativeLoopModifiersV1>(source).ToManaged();
    }
}
