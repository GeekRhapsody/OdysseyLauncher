using System.Globalization;
using System.Security.Cryptography;
using System.Text;

namespace Launcher.Core.Profiles;

/// <summary>
/// A profile's PIN (P2, A5 Profiles, "The PIN"; optional, and any profile's, from P4): 4 to 8 digits, kept only as a salted hash in secrets.toml
/// (<c>[profiles.&lt;id&gt;] pin</c>). A deterrent for whoever is at the screen, not security against someone with the
/// files: a hash of so few digits is guessed in seconds, which is why it lives in the file that's never logged or shown.
/// </summary>
public static class Pins
{
    public const int MinLength = 4;
    public const int MaxLength = 8;

    private const string Scheme = "pbkdf2-sha256";
    private const int Iterations = 100_000;
    private const int MaxIterations = 10_000_000;
    private const int SaltBytes = 16;
    private const int HashBytes = 32;

    /// <summary>4 to 8 ASCII digits.</summary>
    public static bool IsValid(string? pin)
    {
        if (pin is null || pin.Length is < MinLength or > MaxLength)
        {
            return false;
        }

        foreach (var c in pin)
        {
            if (c is < '0' or > '9')
            {
                return false;
            }
        }

        return true;
    }

    /// <summary>
    /// <c>pbkdf2-sha256$&lt;iterations&gt;$&lt;salt&gt;$&lt;hash&gt;</c>, base64, a new salt each time. Takes tens of
    /// milliseconds: never on the main thread.
    /// </summary>
    public static string Hash(string pin)
    {
        if (!IsValid(pin))
        {
            throw new ArgumentException("A PIN is 4 to 8 digits.", nameof(pin));
        }

        var salt = RandomNumberGenerator.GetBytes(SaltBytes);
        var hash = Derive(pin, salt, Iterations);
        return string.Create(CultureInfo.InvariantCulture, $"{Scheme}${Iterations}${Convert.ToBase64String(salt)}${Convert.ToBase64String(hash)}");
    }

    /// <summary>Whether <paramref name="hash"/> is one <see cref="Hash"/> could have written; a profile with none (or a broken one) has no PIN (P4).</summary>
    public static bool IsHash(string? hash) => TryParse(hash, out _, out _, out _);

    /// <summary>Whether <paramref name="pin"/> is the one <paramref name="hash"/> was made from, compared in constant time. False for no hash or a broken one.</summary>
    public static bool Verify(string? pin, string? hash)
    {
        if (!IsValid(pin) || !TryParse(hash, out var iterations, out var salt, out var expected))
        {
            return false;
        }

        return CryptographicOperations.FixedTimeEquals(Derive(pin!, salt, iterations), expected);
    }

    private static byte[] Derive(string pin, byte[] salt, int iterations) =>
        Rfc2898DeriveBytes.Pbkdf2(Encoding.UTF8.GetBytes(pin), salt, iterations, HashAlgorithmName.SHA256, HashBytes);

    private static bool TryParse(string? text, out int iterations, out byte[] salt, out byte[] hash)
    {
        iterations = 0;
        salt = hash = [];
        var parts = text?.Split('$');
        if (parts is not [Scheme, var count, var saltText, var hashText]
            || !int.TryParse(count, NumberStyles.None, CultureInfo.InvariantCulture, out iterations)
            || iterations is < 1 or > MaxIterations)
        {
            return false;
        }

        try
        {
            salt = Convert.FromBase64String(saltText);
            hash = Convert.FromBase64String(hashText);
        }
        catch (FormatException)
        {
            // A hand-edited value: treated as no PIN, so a new one is set.
            return false;
        }

        return salt.Length >= 8 && hash.Length == HashBytes;
    }
}

/// <summary>
/// Wrong PIN tries (P2, A5 Profiles, "The PIN"): after <see cref="FreeTries"/> wrong in a row, a profile's PIN is locked
/// for <see cref="LockTime"/>, and again after each further wrong one, until a right one. Kept in memory only, so a
/// restart clears it: a deterrent, as the PIN is.
/// </summary>
public sealed class PinLock(TimeProvider clock)
{
    public const int FreeTries = 5;
    public static readonly TimeSpan LockTime = TimeSpan.FromSeconds(30);

    private readonly TimeProvider _clock = clock ?? throw new ArgumentNullException(nameof(clock));
    private readonly Dictionary<string, (int Wrong, DateTimeOffset Until)> _profiles = new(StringComparer.Ordinal);

    /// <summary>How long until <paramref name="profileId"/>'s PIN may be tried again; null: now.</summary>
    public TimeSpan? Remaining(string profileId)
    {
        ArgumentNullException.ThrowIfNull(profileId);
        if (!_profiles.TryGetValue(profileId, out var state))
        {
            return null;
        }

        var left = state.Until - _clock.GetUtcNow();
        return left > TimeSpan.Zero ? left : null;
    }

    public void Wrong(string profileId)
    {
        ArgumentNullException.ThrowIfNull(profileId);
        var wrong = (_profiles.TryGetValue(profileId, out var state) ? state.Wrong : 0) + 1;
        var until = wrong >= FreeTries ? _clock.GetUtcNow() + LockTime : DateTimeOffset.MinValue;
        _profiles[profileId] = (wrong, until);
    }

    public void Right(string profileId)
    {
        ArgumentNullException.ThrowIfNull(profileId);
        _profiles.Remove(profileId);
    }
}
