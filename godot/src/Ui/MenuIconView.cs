using Godot;
using Launcher.Core.Theming;

namespace Launcher.App.Ui;

/// <summary>
/// One of <see cref="MenuIcons"/>, drawn square in a colour of the menus' palette. The colour is read as it's drawn, so
/// a theme switch recolours it (<see cref="UiStyle.Apply"/> redraws every control it walks), which a texture's
/// <c>Modulate</c> wouldn't follow.
/// </summary>
public sealed partial class MenuIconView : Control
{
    private readonly MenuIcon _icon;
    private MenuRole _role;

    public MenuIconView(MenuIcon icon, MenuRole role, float size)
    {
        _icon = icon;
        _role = role;
        CustomMinimumSize = new Vector2(size, size);
        SizeFlagsVertical = SizeFlags.ShrinkCenter;
        MouseFilter = MouseFilterEnum.Ignore;
    }

    public MenuRole Role
    {
        get => _role;
        set
        {
            if (_role != value)
            {
                _role = value;
                QueueRedraw();
            }
        }
    }

    public override void _Draw()
    {
        if (MenuIcons.Get(_icon) is { } texture)
        {
            DrawTextureRect(texture, new Rect2(Vector2.Zero, Size), false, UiStyle.Colour(_role));
        }
    }
}
