using System;
using System.IO;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;

namespace Sam.Policy;

/// <summary>
/// Managed boundary for the versioned Zig queue-capacity validator.
/// Callers retain ownership of queue storage; the native function only checks counters.
/// </summary>
internal static partial class ZigQueueGuard
{
    private const string LibraryName = "ivhs_sam_zig";

    static ZigQueueGuard()
    {
        NativeLibrary.SetDllImportResolver(typeof(ZigQueueGuard).Assembly, ResolveLibrary);
    }

    private static IntPtr ResolveLibrary(string libraryName, Assembly assembly, DllImportSearchPath? searchPath)
    {
        if (!string.Equals(libraryName, LibraryName, StringComparison.Ordinal))
            return IntPtr.Zero;

        string fileName = RuntimeInformation.IsOSPlatform(OSPlatform.Windows)
            ? "ivhs_sam_zig.dll"
            : RuntimeInformation.IsOSPlatform(OSPlatform.OSX)
                ? "libivhs_sam_zig.dylib"
                : "libivhs_sam_zig.so";

        for (DirectoryInfo? directory = new(AppContext.BaseDirectory);
             directory is not null;
             directory = directory.Parent)
        {
            string candidate = Path.Combine(directory.FullName, "zig", "zig-out", "lib", fileName);
            if (File.Exists(candidate))
                return NativeLibrary.Load(candidate);
        }

        throw new DllNotFoundException(
            $"The Zig native library '{fileName}' was not found under the repository zig/zig-out/lib directory.");
    }

    [LibraryImport(LibraryName, EntryPoint = "ivhs_sam_zig_abi_version")]
    [UnmanagedCallConv(CallConvs = [typeof(CallConvCdecl)])]
    private static partial uint NativeAbiVersion();

    [LibraryImport(LibraryName, EntryPoint = "ivhs_sam_validate_queue_reservation")]
    [UnmanagedCallConv(CallConvs = [typeof(CallConvCdecl)])]
    private static partial byte NativeValidateQueueReservation(
        uint capacity, uint used, uint requested, out uint remaining);

    public static bool TryReserve(uint capacity, uint used, uint requested, out uint remaining)
    {
        remaining = 0;
        if (NativeAbiVersion() != 1u)
            return false;

        return NativeValidateQueueReservation(capacity, used, requested, out remaining) == 0;
    }
}
