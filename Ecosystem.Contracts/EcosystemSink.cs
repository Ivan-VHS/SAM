using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;
using Ecosystem.Contracts;

namespace Ecosystem.Telemetry;

public static class EcosystemSink
{
    private static readonly JsonSerializerOptions SerializerOptions = new()
    {
        WriteIndented = true,
        PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
        Converters = { new JsonStringEnumConverter(JsonNamingPolicy.CamelCase) }
    };

    public static string WriteReport(RunReport report, string? rootOverride = null)
    {
        RunReportValidator.Validate(report);

        var baseDirectory = Path.GetFullPath(rootOverride ?? ResolveDefaultRoot());
        Directory.CreateDirectory(baseDirectory);

        var timestamp = report.TimestampUtc.ToString("yyyyMMdd'T'HHmmssfff'Z'", CultureInfo.InvariantCulture);
        var components = new[]
        {
            report.Author,
            report.TaskName,
            report.Repo,
            report.GameId,
            report.Phase.ToString(),
            report.LoopIndex.ToString("D3", CultureInfo.InvariantCulture),
            timestamp,
            report.Seed
        };

        var safeName = string.Join("_", components.Select(SanitizeComponent));
        var targetPath = Path.Combine(baseDirectory, $"{safeName}.json");
        var temporaryPath = Path.Combine(baseDirectory, $".{safeName}.{Guid.NewGuid():N}.tmp");

        try
        {
            var json = JsonSerializer.SerializeToUtf8Bytes(report, SerializerOptions);
            using (var stream = new FileStream(
                temporaryPath,
                FileMode.CreateNew,
                FileAccess.Write,
                FileShare.None,
                bufferSize: 16 * 1024,
                options: FileOptions.WriteThrough))
            {
                stream.Write(json);
                stream.Flush(flushToDisk: true);
            }

            File.Move(temporaryPath, targetPath, overwrite: true);
            return targetPath;
        }
        finally
        {
            if (File.Exists(temporaryPath))
                File.Delete(temporaryPath);
        }
    }

    private static string ResolveDefaultRoot()
    {
        var duckState = Environment.GetEnvironmentVariable("DUCKOS_STATE_HOME");
        if (!string.IsNullOrWhiteSpace(duckState))
            return Path.Combine(duckState, "Arcade1B", "C#");

        var xdgState = Environment.GetEnvironmentVariable("XDG_STATE_HOME");
        if (!string.IsNullOrWhiteSpace(xdgState))
            return Path.Combine(xdgState, "Arcade1B", "C#");

        var appData = Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData);
        if (string.IsNullOrWhiteSpace(appData))
            appData = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);

        if (string.IsNullOrWhiteSpace(appData))
            appData = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), ".local", "share");

        return Path.Combine(appData, "Arcade1B", "C#");
    }

    private static string SanitizeComponent(string value)
    {
        var builder = new StringBuilder(value.Length);
        foreach (var character in value)
        {
            if (char.IsLetterOrDigit(character) || character is '.' or '_' or '-')
                builder.Append(character);
            else
                builder.Append('_');
        }

        var sanitized = builder.ToString().Trim('.', '_', '-', ' ');
        if (string.IsNullOrEmpty(sanitized))
            sanitized = "item";

        if (sanitized.Length <= 40)
            return sanitized;

        var digest = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(sanitized)))[..8].ToLowerInvariant();
        return $"{sanitized[..31]}-{digest}";
    }
}
