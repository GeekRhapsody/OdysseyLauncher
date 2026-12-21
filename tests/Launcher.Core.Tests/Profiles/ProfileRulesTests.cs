using Launcher.Core.Config;
using Launcher.Core.Profiles;

namespace Launcher.Core.Tests.Profiles;

/// <summary>Who may do what (P2, A5 Profiles, "Roles"; P4's optional PINs): <see cref="ProfileRules"/>.</summary>
public sealed class ProfileRulesTests
{
    private static readonly Profile Claudio = new("claudio", "Claudio", Role: ProfileRole.Admin, HasPin: true);
    private static readonly Profile Bea = new("bea", "Bea", Role: ProfileRole.Admin);
    private static readonly Profile Anna = new("anna", "Anna", HasPin: true);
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
    public void The_last_Admin_and_the_last_profile_are_never_removed()
    {
        Assert.False(As(Claudio, Claudio, Anna, Ben).CanRemove(Claudio));
        Assert.True(As(Claudio, Claudio, Anna, Ben).CanRemove(Anna));
        Assert.False(As(Claudio, Claudio).CanRemove(Claudio));
        Assert.True(As(Claudio, Claudio, Bea).CanRemove(Claudio));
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
    public void Every_profile_sets_its_own_PIN_and_an_Admin_anyone_s()
    {
        var admin = As(Claudio, Claudio, Bea, Anna, Ben);
        var user = As(Ben, Claudio, Anna, Ben);

        Assert.True(admin.CanSetPin(Claudio));
        Assert.True(admin.CanSetPin(Bea));
        Assert.True(admin.CanSetPin(Anna));
        Assert.True(admin.CanSetPin(Ben));
        Assert.True(user.CanSetPin(Ben));
        Assert.False(user.CanSetPin(Anna));
        Assert.False(user.CanSetPin(Claudio));
    }

    [Fact]
    public void The_PIN_is_asked_for_a_profile_with_one_that_isn_t_the_current_profile_whatever_its_role()
    {
        var user = As(Ben, Claudio, Bea, Anna, Ben);
        var admin = As(Claudio, Claudio, Bea, Anna, Ben);

        Assert.True(user.NeedsPin(Claudio));
        Assert.True(user.NeedsPin(Anna));
        Assert.False(user.NeedsPin(Bea));
        Assert.False(user.NeedsPin(Ben));
        Assert.False(admin.NeedsPin(Claudio));
        Assert.False(admin.NeedsPin(Bea));
        Assert.True(admin.NeedsPin(Anna));
    }

    [Fact]
    public void The_launcher_starts_on_the_picker_after_a_profile_with_a_PIN_whatever_its_role()
    {
        Assert.True(As(Claudio, Claudio, Anna).StartsOnPicker);
        Assert.True(As(Anna, Claudio, Anna).StartsOnPicker);
        Assert.False(As(Bea, Bea, Ben).StartsOnPicker);
        Assert.False(As(Ben, Bea, Ben).StartsOnPicker);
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
        Assert.True(With(StartPicker.Always, Ben, Claudio, Ben).StartsOnPicker);
        Assert.True(With(StartPicker.Pin, Claudio, Claudio, Ben).StartsOnPicker);
        Assert.False(With(StartPicker.Pin, Ben, Claudio, Ben).StartsOnPicker);
    }
}
