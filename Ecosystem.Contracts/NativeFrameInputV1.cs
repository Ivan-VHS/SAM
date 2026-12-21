using Ecosystem.Contracts;

using System.Runtime.InteropServices;

namespace Ecosystem.Contracts.Interop;

[StructLayout(LayoutKind.Sequential, Pack = 4)]
public struct NativeFrameInputV1
{
    public uint StructSize;
    public ushort AbiMajor;
    public ushort AbiMinor;
    public uint Kind;
    public uint Reserved0;
    public ulong Sequence;
    public ulong CapturedMonotonicNs;
    public ulong DeviceId;
    public uint Code;
    public int ValueX;
    public int ValueY;
    public uint Reserved1;

    public static NativeFrameInputV1 FromManaged(FrameInput value)
    {
        if (value.Sequence == 0)
            throw new ArgumentOutOfRangeException(nameof(value), "Frame input sequence numbers start at one.");

        return new NativeFrameInputV1
        {
            StructSize = (uint)Marshal.SizeOf<NativeFrameInputV1>(),
            AbiMajor = 1,
            AbiMinor = 0,
            Kind = value.Kind,
            Reserved0 = 0,
            Sequence = value.Sequence,
            CapturedMonotonicNs = value.CapturedMonotonicNs,
            DeviceId = value.DeviceId,
            Code = value.Code,
            ValueX = value.ValueX,
            ValueY = value.ValueY,
            Reserved1 = 0
        };
    }

    public readonly FrameInput ToManaged()
    {
        if (StructSize != Marshal.SizeOf<NativeFrameInputV1>()
            || AbiMajor != 1
            || Reserved0 != 0
            || Reserved1 != 0
            || Sequence == 0)
        {
            throw new InvalidDataException("Native frame input does not match ABI v1.");
        }

        return new FrameInput(
            Kind,
            Sequence,
            CapturedMonotonicNs,
            DeviceId,
            Code,
            ValueX,
            ValueY
        );
    }
}

public static class FrameInputInterop
{
    public static int Size => Marshal.SizeOf<NativeFrameInputV1>();

    public static void Write(FrameInput value, Span<byte> destination)
    {
        if (destination.Length < Size)
            throw new ArgumentException("The destination buffer is too small.", nameof(destination));

        var native = NativeFrameInputV1.FromManaged(value);
        MemoryMarshal.Write(destination, in native);
    }

    public static FrameInput Read(ReadOnlySpan<byte> source)
    {
        if (source.Length < Size)
            throw new ArgumentException("The source buffer is too small.", nameof(source));

        return MemoryMarshal.Read<NativeFrameInputV1>(source).ToManaged();
    }
}
