using System.Runtime.InteropServices;
using System.Text.Json;
using Ecosystem.Contracts;
using Ecosystem.Contracts.Interop;
using Ecosystem.Telemetry;

static void Require(bool condition, string message)
{
    if (!condition)
        throw new InvalidOperationException(message);
}

static void RequireThrows<TException>(Action action, string message)
    where TException : Exception
{
    try
    {
        action();
    }
    catch (TException)
    {
        return;
    }

    throw new InvalidOperationException(message);
}

var report = new RunReport(
    Repo: "Ivan-VHS/DAK",
    Account: "Ivan-VHS",
    GameId: "01",
    Seed: "smoke-seed-0001",
    Phase: GamePhase.LoopA,
    LoopIndex: 1,
    Score: 100,
    Combo: 4,
    FuelOrTimer: 12.5,
    P95FrameMs: 6.8,
    P99FrameMs: 7.1,
    TaskName: "contract-smoke",
    Author: "ecosystem-ci",
    TimestampUtc: DateTimeOffset.UtcNow
);

RunReportValidator.Validate(report);
Require(ArcadeGameUri.TryParse("arcade1b://game/12", out var gameId) && gameId == "12",
    "The Arcade1B URI parser did not accept a valid game URI.");
Require(ArcadeGameUri.Build("01") == "arcade1b://game/01",
    "The Arcade1B URI builder returned an unexpected value.");
Require(!ArcadeGameUri.TryParse("arcade1b://game/123", out _),
    "The Arcade1B URI parser accepted a non-two-digit game ID.");
Require(!ArcadeGameUri.TryParse("arcade1b://other/12", out _),
    "The Arcade1B URI parser accepted an unexpected host.");
Require(!ArcadeGameUri.TryParse("arcade1b://game//12", out _),
    "The Arcade1B URI parser accepted a non-canonical path.");
Require(!ArcadeGameUri.TryParse("arcade1b://game/12/", out _),
    "The Arcade1B URI parser accepted a trailing slash.");

var budget = new FrameBudget(report.Seed, MaxP95FrameMs: 8.0, MaxP99FrameMs: 9.0);
Require(FrameBudgetEvaluator.Evaluate(report, budget).Health == ProfileHealth.Healthy,
    "A report within the frame budget was marked unhealthy.");
Require(FrameBudgetEvaluator.Evaluate(report, budget with { Seed = "different-seed" }).Health
        == ProfileHealth.IncomparableSeed,
    "A report with a different seed was compared to the baseline.");
Require(FrameBudgetEvaluator.Evaluate(report, budget with { MaxP95FrameMs = 6.0 }).Health
        == ProfileHealth.Degraded,
    "A report exceeding the P95 budget was not marked degraded.");

var managedModifiers = new LoopModifiers(1.25f, 0.9f, true, false, true);
Span<byte> bytes = stackalloc byte[LoopModifiersInterop.Size];
LoopModifiersInterop.Write(managedModifiers, bytes);
var restoredModifiers = LoopModifiersInterop.Read(bytes);
Require(restoredModifiers == managedModifiers, "The Span<T> native interop round-trip failed.");
Require(LoopModifiersInterop.Size == 12, "The C# native structure size is not 12 bytes.");
Require(Marshal.OffsetOf<NativeLoopModifiersV1>(nameof(NativeLoopModifiersV1.InvertPolarity)).ToInt32() == 8,
    "The C# native flag offset does not match the C ABI.");

var frameInput = new FrameInput(
    Kind: 2,
    Sequence: 17,
    CapturedMonotonicNs: 123456789,
    DeviceId: 9,
    Code: 32,
    ValueX: -100,
    ValueY: 100
);
Span<byte> frameBytes = stackalloc byte[FrameInputInterop.Size];
FrameInputInterop.Write(frameInput, frameBytes);
Require(FrameInputInterop.Read(frameBytes) == frameInput,
    "The frame-input Span<T> round-trip failed.");
Require(FrameInputInterop.Size == 56, "The frame-input native structure size is not 56 bytes.");
Require(Marshal.OffsetOf<NativeFrameInputV1>(nameof(NativeFrameInputV1.Sequence)).ToInt32() == 16,
    "The frame-input sequence offset does not match the C ABI.");

var tempRoot = Path.Combine(Path.GetTempPath(), "ecosystem-contracts", Guid.NewGuid().ToString("N"));
try
{
    var reportPath = EcosystemSink.WriteReport(report, tempRoot);
    Require(File.Exists(reportPath), "The telemetry sink did not write the report.");
    var json = await File.ReadAllTextAsync(reportPath);
    using var document = JsonDocument.Parse(json);
    Require(document.RootElement.GetProperty("gameId").GetString() == "01",
        "The telemetry JSON did not preserve the game ID.");
    Require(document.RootElement.GetProperty("phase").GetString() == "loopA",
        "The telemetry JSON did not serialize the phase as a stable string.");

    var secondPath = EcosystemSink.WriteReport(report, tempRoot);
    Require(secondPath == reportPath, "Writing the same run did not replace the previous report atomically.");
    Require(!Directory.EnumerateFiles(tempRoot, "*.tmp").Any(),
        "The telemetry sink left a temporary file behind.");
}
finally
{
    if (Directory.Exists(tempRoot))
        Directory.Delete(tempRoot, recursive: true);
}

RequireThrows<ArgumentException>(
    () => RunReportValidator.Validate(report with { P99FrameMs = 2.0 }),
    "The report validator accepted P99 lower than P95.");

Console.WriteLine("ECOSYSTEM_CONTRACTS_SMOKE:PASS");
