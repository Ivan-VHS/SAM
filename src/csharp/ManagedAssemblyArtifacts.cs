using System.Security.Cryptography;

namespace Sam.Policy;

/// <summary>
/// Describes a managed .NET DLL as a build/release artifact. Inspection never loads
/// the assembly or executes module initializers.
/// </summary>
public sealed record ManagedAssemblyMetadata(
    string FullPath,
    string Architecture,
    long FileSize,
    string Sha256,
    uint ClrHeaderRva,
    uint ClrHeaderSize);

public static class ManagedAssemblyArtifacts
{
    private const long MaximumFileSize = 512L * 1024L * 1024L;
    private const ushort ImageFileDll = 0x2000;
    private const ushort Pe32Magic = 0x010b;
    private const ushort Pe32PlusMagic = 0x020b;
    private const int MaximumSections = 96;
    private const int ClrDirectoryIndex = 14;

    public static ManagedAssemblyMetadata Inspect(string path)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(path);
        var fullPath = Path.GetFullPath(path);
        if (!string.Equals(Path.GetExtension(fullPath), ".dll", StringComparison.OrdinalIgnoreCase))
            throw new InvalidDataException("SAM assembly artifact must use the .dll extension.");

        using var stream = new FileStream(
            fullPath, FileMode.Open, FileAccess.Read, FileShare.Read, 64 * 1024,
            FileOptions.SequentialScan);
        if (stream.Length < 64 || stream.Length > MaximumFileSize)
            throw new InvalidDataException("SAM managed DLL size is outside the supported bounds.");

        Span<byte> dosHeader = stackalloc byte[64];
        stream.Position = 0;
        stream.ReadExactly(dosHeader);
        if (dosHeader[0] != (byte)'M' || dosHeader[1] != (byte)'Z')
            throw new InvalidDataException("SAM .dll artifact is missing the DOS MZ signature.");

        var peOffset = ReadUInt32(dosHeader, 0x3c);
        RequireRange(stream, peOffset, 24, "PE/COFF header");
        stream.Position = peOffset;

        Span<byte> peHeader = stackalloc byte[24];
        stream.ReadExactly(peHeader);
        if (peHeader[0] != (byte)'P' || peHeader[1] != (byte)'E'
            || peHeader[2] != 0 || peHeader[3] != 0)
            throw new InvalidDataException("SAM .dll artifact is missing the PE signature.");

        var machine = ReadUInt16(peHeader, 4);
        var sectionCount = ReadUInt16(peHeader, 6);
        var optionalHeaderSize = ReadUInt16(peHeader, 20);
        var characteristics = ReadUInt16(peHeader, 22);
        if (sectionCount > MaximumSections)
            throw new InvalidDataException("SAM managed DLL declares too many PE sections.");
        if ((characteristics & ImageFileDll) == 0)
            throw new InvalidDataException("SAM assembly artifact is not marked as a DLL.");

        var optionalHeaderOffset = checked((long)peOffset + 24L);
        RequireRange(stream, optionalHeaderOffset, optionalHeaderSize, "optional header");
        var optionalHeader = new byte[optionalHeaderSize];
        stream.Position = optionalHeaderOffset;
        stream.ReadExactly(optionalHeader);

        if (optionalHeader.Length < 2)
            throw new InvalidDataException("SAM DLL optional header is truncated.");

        var magic = ReadUInt16(optionalHeader, 0);
        var (architecture, directoryCountOffset, directoryTableOffset) = magic switch
        {
            Pe32Magic => (Architecture(machine, false), 92, 96),
            Pe32PlusMagic => (Architecture(machine, true), 108, 112),
            _ => throw new InvalidDataException("SAM DLL has an unsupported PE optional-header format.")
        };

        if (optionalHeader.Length < directoryCountOffset + sizeof(uint))
            throw new InvalidDataException("SAM DLL optional header does not contain a data-directory count.");

        var directoryCount = ReadUInt32(optionalHeader, directoryCountOffset);
        var availableDirectories = (optionalHeader.Length - directoryTableOffset) / 8;
        if (directoryCount > availableDirectories || directoryCount <= ClrDirectoryIndex)
            throw new InvalidDataException("SAM DLL has no complete CLR runtime directory.");

        var clrEntryOffset = checked(directoryTableOffset + ClrDirectoryIndex * 8);
        var clrHeaderRva = ReadUInt32(optionalHeader, clrEntryOffset);
        var clrHeaderSize = ReadUInt32(optionalHeader, clrEntryOffset + 4);
        if (clrHeaderRva == 0 || clrHeaderSize < 0x48)
            throw new InvalidDataException("SAM .dll artifact is a native PE DLL, not a managed CLR assembly.");

        var sectionTableOffset = checked(optionalHeaderOffset + optionalHeaderSize);
        var sectionTableSize = checked((long)sectionCount * 40L);
        RequireRange(stream, sectionTableOffset, sectionTableSize, "section table");

        stream.Position = 0;
        var digest = Convert.ToHexString(SHA256.HashData(stream)).ToLowerInvariant();
        return new ManagedAssemblyMetadata(
            fullPath, architecture, stream.Length, digest, clrHeaderRva, clrHeaderSize);
    }

    public static ManagedAssemblyMetadata Verify(string path, string expectedSha256)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(expectedSha256);
        if (expectedSha256.Length != 64
            || expectedSha256.Any(character =>
                !((character >= '0' && character <= '9') || (character >= 'a' && character <= 'f'))))
            throw new ArgumentException("Expected SHA-256 must be 64 lowercase hexadecimal characters.",
                nameof(expectedSha256));

        var metadata = Inspect(path);
        var expected = Convert.FromHexString(expectedSha256);
        var actual = Convert.FromHexString(metadata.Sha256);
        if (!CryptographicOperations.FixedTimeEquals(actual, expected))
            throw new InvalidDataException("SAM managed DLL SHA-256 does not match the pinned artifact digest.");

        return metadata;
    }

    private static string Architecture(ushort machine, bool pe32Plus)
    {
        var value = machine switch
        {
            0x014c => "x86",
            0x8664 => "x86_64",
            0xAA64 => "aarch64",
            0x01c4 => "arm",
            _ => $"unknown-0x{machine:x4}"
        };
        if (pe32Plus && value == "x86")
            throw new InvalidDataException("SAM DLL machine and PE32+ bitness do not match.");
        if (!pe32Plus && (value == "x86_64" || value == "aarch64"))
            throw new InvalidDataException("SAM DLL machine and PE32 bitness do not match.");
        return value;
    }

    private static ushort ReadUInt16(ReadOnlySpan<byte> bytes, int offset) =>
        System.Buffers.Binary.BinaryPrimitives.ReadUInt16LittleEndian(bytes.Slice(offset, sizeof(ushort)));

    private static uint ReadUInt32(ReadOnlySpan<byte> bytes, int offset) =>
        System.Buffers.Binary.BinaryPrimitives.ReadUInt32LittleEndian(bytes.Slice(offset, sizeof(uint)));

    private static void RequireRange(FileStream stream, long offset, long size, string label)
    {
        if (offset < 0 || size < 0 || offset > stream.Length || size > stream.Length - offset)
            throw new InvalidDataException($"SAM DLL has a truncated {label}.");
    }
}
