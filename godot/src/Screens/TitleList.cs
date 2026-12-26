using System;
using Godot;
using Launcher.App.Grid;
using Launcher.App.Ui;
using Launcher.Core.Theming;

namespace Launcher.App.Screens;

/// <summary>
/// The games' titles as a list, on the left of the screen, for the list layout: the games grid shows the focused game's
/// model beside it (<see cref="Grid.GridShape.List"/>). It follows the grid's scroll, a line per title, so the two move
/// together; the focused title stays on a line a third of the way down, under a highlight. A fixed pool of labels is
/// re-bound as titles scroll into view, so a frame allocates nothing. Part of the overlay, at its base size.
/// </summary>
public sealed partial class TitleList : Control
{
    private const float RowHeight = 34;
    private const float FocusShare = 0.36f;
    private const float FadeRows = 1.5f;
    private const float BadgeSize = 18;
    private const float BadgeStep = 24;

    private readonly Label[] _titles;
    private readonly Label[] _systems;
    private readonly int[] _bound;

    // Each title's badges (GameBadges), before its system: the star at the right, then the cloud, as on the items.
    private readonly TextureRect[] _stars;
    private readonly TextureRect[] _clouds;
    private readonly GameBadges[] _badges;
    private bool _showBadges;
    private readonly Panel _highlight;
    private readonly StyleBoxFlat _box;
    private readonly LabelSettings _plain;
    private readonly LabelSettings _focused;
    private readonly LabelSettings _systemStyle;
    private GamesSource? _source;
    private bool _showSystems;
    private float _scroll = float.NaN;
    private int _focus = -1;

    public TitleList()
    {
        Name = "TitleList";
        MouseFilter = MouseFilterEnum.Ignore;
        ClipContents = true;
        Visible = false;

        // Under the heading (title and system) and above the hints, on the left half.
        SetAnchorsPreset(LayoutPreset.LeftWide);
        OffsetLeft = 36;
        OffsetRight = 36 + 540;
        OffsetTop = 150;
        OffsetBottom = -64;

        // The colours are the theme's, set by Use: the launcher's own until then.
        _box = new StyleBoxFlat();
        _box.SetCornerRadiusAll(4);
        _highlight = new Panel { MouseFilter = MouseFilterEnum.Ignore, Size = new Vector2(540, RowHeight) };
        _highlight.AddThemeStyleboxOverride("panel", _box);
        AddChild(_highlight);

        var shadow = new Color(0, 0, 0, 0.7f);
        _plain = new LabelSettings { FontSize = 19, ShadowColor = shadow, ShadowSize = 3, ShadowOffset = Vector2.Zero };
        _focused = new LabelSettings { FontSize = 19, FontColor = Colors.White, ShadowColor = shadow, ShadowSize = 3, ShadowOffset = Vector2.Zero };
        _systemStyle = new LabelSettings { FontSize = 14, ShadowColor = shadow, ShadowSize = 3, ShadowOffset = Vector2.Zero };
        Use(OverlayPalette.Legacy);

        // Enough labels for the tallest list (2160p is the same 800-high base, stretched; the small UI size's is taller)
        // and one coming in at each end.
        var pool = (int)(800 / UiStyle.SmallScale / RowHeight) + 3;
        _titles = new Label[pool];
        _systems = new Label[pool];
        _bound = new int[pool];
        _stars = new TextureRect[pool];
        _clouds = new TextureRect[pool];
        _badges = new GameBadges[pool];
        Array.Fill(_bound, -1);
        for (var i = 0; i < pool; i++)
        {
            _titles[i] = new Label
            {
                LabelSettings = _plain,
                MouseFilter = MouseFilterEnum.Ignore,
                ClipText = true,
                TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis,
                VerticalAlignment = VerticalAlignment.Center,
                Size = new Vector2(520, RowHeight),
                Visible = false,
            };
            AddChild(_titles[i]);
            _systems[i] = new Label
            {
                LabelSettings = _systemStyle,
                MouseFilter = MouseFilterEnum.Ignore,
                ClipText = true,
                HorizontalAlignment = HorizontalAlignment.Right,
                VerticalAlignment = VerticalAlignment.Center,
                Size = new Vector2(160, RowHeight),
                Visible = false,
            };
            AddChild(_systems[i]);
            _stars[i] = Badge(BadgeIcons.FavouriteColour);
            _clouds[i] = Badge(BadgeIcons.RemoteColour);
        }
    }

    /// <summary>Main thread, once the icons are loaded: whether the games' badges show beside their titles (<c>[ui] show_badges</c>).</summary>
    public void ShowBadges(bool shown)
    {
        _showBadges = shown;
        for (var i = 0; i < _badges.Length; i++)
        {
            _stars[i].Texture = BadgeIcons.Favourite;
            _clouds[i].Texture = BadgeIcons.Remote;
        }

        RefreshTitles();
    }

    private TextureRect Badge(Color colour)
    {
        var badge = new TextureRect
        {
            SelfModulate = colour,
            ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
            StretchMode = TextureRect.StretchModeEnum.KeepAspectCentered,
            TextureFilter = TextureFilterEnum.LinearWithMipmaps,
            MouseFilter = MouseFilterEnum.Ignore,
            Size = new Vector2(BadgeSize, BadgeSize),
            Visible = false,
        };
        AddChild(badge);
        return badge;
    }

    /// <summary>Main thread: the list takes the theme's colours (A6 Menus). Its labels share these settings, so each lays out once.</summary>
    public void Use(OverlayPalette palette)
    {
        _box.BgColor = UiStyle.Colour(palette.ListFocusBox);
        _plain.FontColor = UiStyle.Colour(palette.ListPlain);
        _systemStyle.FontColor = UiStyle.Colour(palette.ListSystem);
    }

    /// <summary>The titles a page (LB, RB) moves through: those that show at once.</summary>
    public int RowsShown => Math.Max(1, (int)(Size.Y / RowHeight) - 1);

    /// <summary>
    /// Main thread: shows the source's titles (null hides the list). <paramref name="showSystems"/> adds each game's
    /// system on the right (Favourites, Recently played and All games).
    /// </summary>
    public void Bind(GamesSource? source, bool showSystems)
    {
        _source = source;
        _showSystems = showSystems;
        Visible = source is not null;
        Array.Fill(_bound, -1);
        _scroll = float.NaN;
        _focus = -1;
        _highlight.Visible = false;
        foreach (var label in _titles)
        {
            label.Visible = false;
        }

        foreach (var label in _systems)
        {
            label.Visible = false;
        }

        for (var i = 0; i < _badges.Length; i++)
        {
            _stars[i].Visible = _clouds[i].Visible = false;
        }
    }

    /// <summary>Main thread: the source's titles changed in place (a scrape, an edit), so the shown ones are set again.</summary>
    public void RefreshTitles()
    {
        Array.Fill(_bound, -1);
        _scroll = float.NaN;
    }

    /// <summary>Main thread, once a frame: the grid's scroll (in titles) and its focus. Allocates nothing.</summary>
    public void Update(float scroll, int focus)
    {
        if (_source is not { } source || (scroll == _scroll && focus == _focus))
        {
            return;
        }

        var height = Size.Y;
        var width = Size.X;
        var focusY = Mathf.Round(height * FocusShare / RowHeight) * RowHeight;
        var focusChanged = focus != _focus;
        _scroll = scroll;
        _focus = focus;

        // Titles from the one above the top to the one below the bottom; label i shows title n where n % pool == i.
        var pool = _titles.Length;
        var first = (int)MathF.Floor(scroll - focusY / RowHeight) - 1;
        for (var n = first; n < first + pool; n++)
        {
            var i = ((n % pool) + pool) % pool;
            var title = _titles[i];
            var system = _systems[i];
            if (n < 0 || n >= source.Count)
            {
                title.Visible = false;
                system.Visible = false;
                _stars[i].Visible = _clouds[i].Visible = false;
                _bound[i] = -1;
                continue;
            }

            if (_bound[i] != n)
            {
                _bound[i] = n;
                title.Text = source.Row(n).Title;
                system.Text = _showSystems ? source.SystemName(n) : string.Empty;
                title.LabelSettings = n == focus ? _focused : _plain;
                _badges[i] = _showBadges ? source.Badges(n) : GameBadges.None;
            }
            else if (focusChanged)
            {
                title.LabelSettings = n == focus ? _focused : _plain;
            }

            // Fades out over the last rows at the top and bottom, as the 3D items fade under the overlay's text.
            var y = focusY + (n - scroll) * RowHeight;
            var alpha = Math.Clamp(Math.Min(y + RowHeight, height - y) / (RowHeight * FadeRows), 0, 1);
            title.Visible = alpha > 0;
            title.Position = new Vector2(14, y);
            var right = PlaceBadges(i, width - (_showSystems ? 176 : 14), y, alpha);
            title.Size = new Vector2(right - 14, RowHeight);
            title.Modulate = new Color(1, 1, 1, alpha);
            system.Visible = _showSystems && alpha > 0;
            if (_showSystems)
            {
                system.Position = new Vector2(width - 174, y);
                system.Modulate = new Color(1, 1, 1, alpha);
            }
        }

        // The highlight goes to the focused title, which the scroll then brings to the focus line.
        _highlight.Visible = focus >= 0 && focus < source.Count;
        _highlight.Position = new Vector2(0, focusY + (focus - scroll) * RowHeight);
        _highlight.Size = new Vector2(width, RowHeight);
    }

    /// <summary>Label <paramref name="i"/>'s badges, ending at <paramref name="right"/>; returns where its title must end.</summary>
    private float PlaceBadges(int i, float right, float y, float alpha)
    {
        right = PlaceBadge(_stars[i], (_badges[i] & GameBadges.Favourite) != 0, right, y, alpha);
        return PlaceBadge(_clouds[i], (_badges[i] & GameBadges.Remote) != 0, right, y, alpha);
    }

    private static float PlaceBadge(TextureRect badge, bool shown, float right, float y, float alpha)
    {
        badge.Visible = shown && alpha > 0;
        if (!shown)
        {
            return right;
        }

        badge.Position = new Vector2(right - BadgeSize, y + (RowHeight - BadgeSize) / 2);
        badge.Modulate = new Color(1, 1, 1, alpha);
        return right - BadgeStep;
    }
}
