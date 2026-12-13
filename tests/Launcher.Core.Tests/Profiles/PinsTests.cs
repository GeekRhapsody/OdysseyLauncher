using Launcher.Core.Profiles;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Profiles;

/// <summary>An Admin's PIN (P2, A5 Profiles, "The PIN"): its form, its hash and wrong tries.</summary>
public sealed class PinsTests
{
    [Theory]
    [InlineData("1234", true)]
    [InlineData("12345678", true)]
    [InlineData("123", false)]
    [InlineData("123456789", false)]
    [InlineData("12a4", false)]
    [InlineData("１２３４", false)]
    [InlineData("", false)]
    [InlineData(null, false)]
    public void A_PIN_is_4_to_8_digits(string? pin, bool valid) => Assert.Equal(valid, Pins.IsValid(pin));

    [Fact]
    public void A_right_PIN_matches_its_hash_and_a_wrong_one_doesn_t()
    {
        var hash = Pins.Hash("2580");

        Assert.StartsWith("pbkdf2-sha256$100000$", hash, StringComparison.Ordinal);
        Assert.DoesNotContain("2580", hash, StringComparison.Ordinal);
        Assert.True(Pins.IsHash(hash));
        Assert.True(Pins.Verify("2580", hash));
        Assert.False(Pins.Verify("2581", hash));
        Assert.False(Pins.Verify("25800", hash));
        Assert.False(Pins.Verify(null, hash));
    }

    [Fact]
    public void Each_hash_has_its_own_salt()
    {
        var first = Pins.Hash("2580");
        var second = Pins.Hash("2580");

        Assert.NotEqual(first, second);
        Assert.True(Pins.Verify("2580", second));
    }

    [Theory]
    [InlineData(null)]
    [InlineData("")]
    [InlineData("2580")]
    [InlineData("sha1$1000$AAAAAAAAAAA=$AAAA")]
    [InlineData("pbkdf2-sha256$0$AAAAAAAAAAAAAAAAAAAAAA==$AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=")]
    [InlineData("pbkdf2-sha256$99999999999$AAAAAAAAAAAAAAAAAAAAAA==$AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=")]
    [InlineData("pbkdf2-sha256$1000$not base64!$AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=")]
    [InlineData("pbkdf2-sha256$1000$AAAAAAAAAAAAAAAAAAAAAA==$AAAA")]
    public void A_broken_hash_is_no_PIN_and_matches_nothing(string? hash)
    {
        Assert.False(Pins.IsHash(hash));
        Assert.False(Pins.Verify("2580", hash));
    }

    [Fact]
    public void Hashing_refuses_a_PIN_that_isn_t_one() => Assert.Throws<ArgumentException>(() => Pins.Hash("12"));

    [Fact]
    public void Five_wrong_tries_lock_the_PIN_for_30_seconds_and_each_after_again()
    {
        var clock = new ManualClock(new DateTimeOffset(2026, 12, 13, 12, 0, 0, TimeSpan.Zero));
        var pins = new PinLock(clock);
        for (var i = 1; i < PinLock.FreeTries; i++)
        {
            pins.Wrong("claudio");
            Assert.Null(pins.Remaining("claudio"));
        }

        pins.Wrong("claudio");
        Assert.Equal(TimeSpan.FromSeconds(30), pins.Remaining("claudio"));
        Assert.Null(pins.Remaining("bea"));

        clock.Advance(TimeSpan.FromSeconds(30));
        Assert.Null(pins.Remaining("claudio"));
        pins.Wrong("claudio");
        Assert.Equal(TimeSpan.FromSeconds(30), pins.Remaining("claudio"));
    }

    [Fact]
    public void A_right_PIN_clears_the_wrong_tries()
    {
        var clock = new ManualClock(DateTimeOffset.UnixEpoch);
        var pins = new PinLock(clock);
        for (var i = 1; i < PinLock.FreeTries; i++)
        {
            pins.Wrong("claudio");
        }

        pins.Right("claudio");
        pins.Wrong("claudio");

        Assert.Null(pins.Remaining("claudio"));
    }
}
