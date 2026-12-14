using Launcher.Core.Config;
using Launcher.Core.Profiles;

namespace Launcher.Core.Tests.Profiles;

/// <summary>Who may do what (P2, A5 Profiles, "Roles"): <see cref="ProfileRules"/>.</summary>
public sealed class ProfileRulesTests
{
    private static readonly Profile Claudio = new("claudio", "Claudio", Role: ProfileRole.Admin);
    private static readonly Profile Bea = new("bea", "Bea", Role: ProfileRole.Admin);
    private static readonly Profile Anna = new("anna", "Anna");
    private static readonly Profile Ben = new("ben", "Ben");

    private static ProfileRules As(Profile current, params Profile[] list) => new ProfileSettings(list, current, null).Rules;

    [Fact]
    public void With_no_profiles_everyone_is_an_Admin()
    {
        var rules = ProfileSettings.None.Rules;

        Assert.True(rules.IsAdmin);
        Assert.All(Enum.GetValues<AdminRight>(), right => Assert.True(rules.Allows(right)));
        Assert.True(rules.CanAdd(ProfileRole.Admin));
        Assert.False(rules.StartsOnPicker);
    }

    [Fact]
    public void An_Admin_has_every_right_and_a_User_none()
    {
        var admin = As(Claudio, Claudio, Anna);
        var user = As(Anna, Claudio, Anna);

        Assert.True(admin.IsAdmin);
        Assert.False(user.IsAdmin);
        foreach (var right in Enum.GetValues<AdminRight>())
        {
            Assert.True(admin.Allows(right), right.ToString());
            Assert.False(user.Allows(right), right.ToString());
        }

        Assert.False(admin.Allows((AdminRight)999));
    }

    [Theory]
    [InlineData(ProfileRole.Admin, ProfileRole.Admin, true)]
    [InlineData(ProfileRole.Admin, ProfileRole.User, true)]
    [InlineData(ProfileRole.User, ProfileRole.Admin, false)]
    [InlineData(ProfileRole.User, ProfileRole.User, true)]
    public void An_Admin_adds_either_role_and_a_User_only_Users(ProfileRole adder, ProfileRole added, bool allowed)
    {
        var rules = adder == ProfileRole.Admin ? As(Claudio, Claudio, Anna) : As(Anna, Claudio, Anna);

        Assert.Equal(allowed, rules.CanAdd(added));
    }

    [Fact]
    public void Only_an_Admin_removes_and_it_removes_either_role()
    {
        var admin = As(Claudio, Claudio, Bea, Anna, Ben);
        var user = As(Anna, Claudio, Bea, Anna, Ben);

        Assert.True(admin.CanRemove(Bea));
        Assert.True(admin.CanRemove(Anna));
        Assert.True(admin.CanRemove(Claudio));
        Assert.False(user.CanRemove(Ben));
        Assert.False(user.CanRemove(Anna));
        Assert.False(user.CanRemove(Claudio));
    }

    [Fact]
    public void The_last_Admin_is_refused_while_others_remain_then_allowed_alone()
    {
        Assert.False(As(Claudio, Claudio, Anna, Ben).CanRemove(Claudio));
        Assert.True(As(Claudio, Claudio, Anna, Ben).CanRemove(Anna));
        Assert.True(As(Claudio, Claudio).CanRemove(Claudio));
    }

    [Fact]
    public void A_User_edits_itself_and_is_refused_another()
    {
        var user = As(Anna, Claudio, Anna, Ben);
        var admin = As(Claudio, Claudio, Anna, Ben);

        Assert.True(user.CanEdit(Anna));
        Assert.False(user.CanEdit(Ben));
        Assert.False(user.CanEdit(Claudio));
        Assert.True(admin.CanEdit(Anna));
        Assert.True(admin.CanEdit(Claudio));
    }

    [Fact]
    public void An_Admin_changes_roles_but_never_the_last_Admin_s()
    {
        var one = As(Claudio, Claudio, Anna);
        var two = As(Claudio, Claudio, Bea, Anna);

        Assert.True(one.CanChangeRole(Anna, ProfileRole.Admin));
        Assert.False(one.CanChangeRole(Claudio, ProfileRole.User));
        Assert.False(one.CanChangeRole(Anna, ProfileRole.User));
        Assert.True(two.CanChangeRole(Bea, ProfileRole.User));
        Assert.True(two.CanChangeRole(Claudio, ProfileRole.User));
        Assert.False(As(Anna, Claudio, Anna, Ben).CanChangeRole(Ben, ProfileRole.Admin));
    }

    [Fact]
    public void An_Admin_sets_any_Admin_s_PIN_and_a_User_none()
    {
        var admin = As(Claudio, Claudio, Bea, Anna);

        Assert.True(admin.CanSetPin(Claudio));
        Assert.True(admin.CanSetPin(Bea));
        Assert.False(admin.CanSetPin(Anna));
        Assert.False(As(Anna, Claudio, Anna).CanSetPin(Claudio));
        Assert.False(As(Anna, Claudio, Anna).CanSetPin(Anna));
    }

    [Fact]
    public void The_PIN_is_asked_for_an_Admin_that_isn_t_the_current_profile()
    {
        var user = As(Anna, Claudio, Bea, Anna, Ben);
        var admin = As(Claudio, Claudio, Bea, Anna);

        Assert.True(user.NeedsPin(Claudio));
        Assert.False(user.NeedsPin(Ben));
        Assert.False(admin.NeedsPin(Claudio));
        Assert.True(admin.NeedsPin(Bea));
        Assert.False(admin.NeedsPin(Anna));
    }

    [Fact]
    public void The_launcher_starts_on_the_picker_after_an_Admin()
    {
        Assert.True(As(Claudio, Claudio, Anna).StartsOnPicker);
        Assert.False(As(Anna, Claudio, Anna).StartsOnPicker);
    }

    [Fact]
    public void The_start_up_picker_can_be_never_shown_or_always_shown_but_never_with_no_profiles()
    {
        static ProfileRules With(StartPicker when, Profile? current, params Profile[] list) =>
            (new ProfileSettings(list, current, null) { StartPicker = when }).Rules;

        Assert.False(With(StartPicker.Never, Claudio, Claudio, Anna).StartsOnPicker);
        Assert.False(With(StartPicker.Never, Anna, Claudio, Anna).StartsOnPicker);
        Assert.True(With(StartPicker.Always, Claudio, Claudio, Anna).StartsOnPicker);
        Assert.True(With(StartPicker.Always, Anna, Claudio, Anna).StartsOnPicker);
        Assert.False(With(StartPicker.Always, null).StartsOnPicker);
        Assert.True(With(StartPicker.Admin, Claudio, Claudio, Anna).StartsOnPicker);
        Assert.False(With(StartPicker.Admin, Anna, Claudio, Anna).StartsOnPicker);
    }
}
