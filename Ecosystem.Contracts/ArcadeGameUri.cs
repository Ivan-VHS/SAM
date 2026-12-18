namespace Ecosystem.Contracts;

public static class ArcadeGameUri
{
    public const string Scheme = "arcade1b";

    public static bool TryParse(string? value, out string gameId)
    {
        gameId = string.Empty;

        if (!Uri.TryCreate(value, UriKind.Absolute, out var uri))
            return false;

        if (!string.Equals(uri.Scheme, Scheme, StringComparison.OrdinalIgnoreCase)
            || !string.Equals(uri.Host, "game", StringComparison.OrdinalIgnoreCase)
            || uri.UserInfo.Length != 0
            || uri.Port != -1
            || uri.Query.Length != 0
            || uri.Fragment.Length != 0)
        {
            return false;
        }

        if (uri.AbsolutePath.Length != 3 || uri.AbsolutePath[0] != '/')
            return false;

        var candidate = uri.AbsolutePath[1..];
        if (candidate.Length != 2 || !char.IsAsciiDigit(candidate[0]) || !char.IsAsciiDigit(candidate[1]))
            return false;

        gameId = candidate;
        return true;
    }

    public static string Build(string gameId)
    {
        ArgumentNullException.ThrowIfNull(gameId);

        if (gameId.Length != 2 || !char.IsAsciiDigit(gameId[0]) || !char.IsAsciiDigit(gameId[1]))
            throw new ArgumentException("Game IDs must contain exactly two ASCII digits.", nameof(gameId));

        return $"{Scheme}://game/{gameId}";
    }
}
