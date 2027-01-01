using Godot;
using Launcher.Core.Models;
using Launcher.Core.Theming;

namespace Launcher.App.Models;

/// <summary>One of a model's moving parts (A7, "Moving parts").</summary>
/// <param name="Path">The node its clips move, from the root of <see cref="ItemTemplate.Scene"/>.</param>
/// <param name="FromMesh">Takes its vertices from where the merged mesh has them to that node's own space.</param>
public readonly record struct ItemPart(NodePath Path, Transform3D FromMesh);

/// <summary>
/// A model remapped onto the launcher's one item shader (A7): every surface merged into one, so a MultiMesh of it is a
/// single draw call. Per vertex, COLOR carries the material's base colour (its linear value's square root) and
/// roughness, and UV2 the face code (which media slot the material is, and which of the template's authored textures it
/// samples) and the face's aspect ratio. A model with idle, focused or launch clips also has its node tree (<see cref="Scene"/>), which the
/// grid duplicates for the cells that play a clip. Built by <see cref="ModelConverter"/>; shared by every grid cell
/// that uses it.
/// </summary>
public sealed class ItemTemplate
{
    /// <summary>Authored textures a template's materials can sample (the shader's <c>authored_1..4</c>). A7's budget is 4 materials.</summary>
    public const int MaxAuthoredTextures = 4;

    /// <summary>In a face code, the texture index of a card's <c>video</c> material: the shader's <c>card_video</c>, which doesn't repeat.</summary>
    public const int CardVideoIndex = MaxAuthoredTextures;

    private readonly SlotChain?[] _chains;
    private readonly bool[] _whole;
    private readonly float[] _slotAspects;
    private readonly Animation?[] _clips;

    public ItemTemplate(ModelCandidate candidate, bool systemCard, ConvertedModel model)
    {
        Key = candidate.Key;
        Path = candidate.Path;
        Description = candidate.Description;
        Tint = candidate.Tint;
        PerGame = candidate.Level == ModelLevel.UserGame;

        // A6 shape = "media": only for a static game template, whose one merged mesh the shader reshapes.
        ShapeFromMedia = !systemCard && !PerGame && candidate.Template?.ShapeFromMedia == true && model.Scene is null;
        ShapeSlot = model.SlotAspects[MediaSlots.Cover] > 0 || model.SlotAspects[MediaSlots.Screenshot] <= 0 ? MediaSlots.Cover : MediaSlots.Screenshot;
        Mesh = model.Mesh;
        Scene = model.Scene;
        Parts = model.Parts;
        Size = model.Size;
        Triangles = model.Triangles;
        Authored = model.Authored;
        HasClear = model.HasClear;
        _clips = model.Clips;
        _slotAspects = model.SlotAspects;
        _chains = new SlotChain?[MediaSlots.Count];
        _whole = new bool[MediaSlots.Count];
        for (var slot = 0; slot < MediaSlots.Count; slot++)
        {
            if (model.SlotAspects[slot] > 0)
            {
                _chains[slot] = candidate.ChainFor(slot, systemCard);
                _whole[slot] = !systemCard && candidate.Template?.ShowsWhole(slot) == true;
            }
        }

        LaunchSeconds = ModelConverter.LaunchSeconds(model.Clips[(int)ModelClip.Launch]);
        VideoPath = systemCard ? candidate.Video : null;
        VideoTexture = model.VideoTexture;

        // A6 Game videos: a theme's game template, on a slot the model has.
        GameVideoSlot = !systemCard && !PerGame && candidate.Template is { VideoSlot: >= 0 and var videoSlot } && model.SlotAspects[videoSlot] > 0 ? videoSlot : -1;
        GameVideoDelay = (candidate.Template?.VideoDelayMs ?? GameTemplate.DefaultVideoDelayMs) / 1000f;
    }

    /// <summary>
    /// The slot whose face plays the focused game's video, in place of its art (its template's <c>video</c>, A6 Game
    /// videos); -1 for none.
    /// </summary>
    public int GameVideoSlot { get; }

    /// <summary>How long a game is focused, in seconds, before its video starts (its template's <c>video_delay_ms</c>).</summary>
    public float GameVideoDelay { get; }

    /// <summary>A system card's video from its theme (A6 Card videos), an absolute path; null for none.</summary>
    public string? VideoPath { get; }

    /// <summary>The authored texture its <c>video</c> material shows when the video isn't playing; -1 for none.</summary>
    public int VideoTexture { get; }

    /// <summary>Whether the card plays a video while it's focused: it has one, and a <c>video</c> material to show it on.</summary>
    public bool HasVideo => VideoPath is not null && VideoTexture >= 0;

    /// <summary><see cref="ModelCandidate.Key"/>: the file, its chains and its tint.</summary>
    public string Key { get; }

    /// <summary>The file it was loaded from.</summary>
    public string Path { get; }

    public string Description { get; }

    /// <summary>The merged rest-pose mesh.</summary>
    public ArrayMesh Mesh { get; }

    /// <summary>The node tree, for a model with clips (not in the scene tree: duplicate it). Null for a static model.</summary>
    public Node3D? Scene { get; }

    /// <summary>
    /// The parts of <see cref="Mesh"/> its clips move (A7, "Moving parts"): the focused cell stays drawn with it, and the
    /// shader moves them. Null when its clips move meshes of <see cref="Scene"/>'s own, or it has none.
    /// </summary>
    public ItemPart[]? Parts { get; }

    /// <summary>The bounding box: the model stands on y = 0, centred on x and z, its largest side 1 m.</summary>
    public Vector3 Size { get; }

    public int Triangles { get; }

    /// <summary>A system card whose plain materials take the system's colour.</summary>
    public bool Tint { get; }

    /// <summary>One game's own model (A7 level 1): drawn on its own node, never in a template's MultiMesh.</summary>
    public bool PerGame { get; }

    /// <summary>
    /// Each game's box takes its shape from its cover and spine (<see cref="BoxShape"/>; the grid reshapes the mesh in
    /// the item shader). Only a static game template's.
    /// </summary>
    public bool ShapeFromMedia { get; }

    /// <summary>
    /// The front slot a reshaped box takes its proportions from: the cover, or for a model with no cover but a
    /// screenshot (a flat screenshot card), the screenshot.
    /// </summary>
    public int ShapeSlot { get; }

    /// <summary>The textures its materials were authored with, by the index their faces carry.</summary>
    public Texture2D?[] Authored { get; }

    /// <summary>
    /// Whether it has see-through materials (A7), which the grid draws in a second pass, blended over everything opaque:
    /// its material gets the clear pass as its next pass.
    /// </summary>
    public bool HasClear { get; }

    /// <summary>How long the launch clip plays before the emulator starts (at most 2 s); 0 without one.</summary>
    public float LaunchSeconds { get; }

    public bool HasClip(ModelClip clip) => Scene is not null && _clips[(int)clip] is not null;

    /// <summary>
    /// A model with an idle clip plays it in every cell, so it's always drawn as nodes; one with only focused or launch
    /// clips is batched, and while the focused cell plays them the shader moves its <see cref="Parts"/>, or without any it
    /// swaps to a node.
    /// </summary>
    public bool AlwaysNodes => PerGame || HasClip(ModelClip.Idle);

    /// <summary>Whether the focused cell needs its node tree (to play a focused or launch clip).</summary>
    public bool FocusNodes => HasClip(ModelClip.Focused) || HasClip(ModelClip.Launch);

    /// <summary>Whether the model has a material for the slot.</summary>
    public bool HasSlot(int slot) => _chains[slot] is not null;

    /// <summary>The slot's fallback chain, or null when the model has no such material.</summary>
    public SlotChain? Chain(int slot) => _chains[slot];

    /// <summary>Whether the slot's art is drawn whole, fitted inside the face (its template's <c>fit = "whole"</c>).</summary>
    public bool ShowsWhole(int slot) => _whole[slot];

    /// <summary>The slot face's width over its height (0 when the model has no such material).</summary>
    public float SlotAspect(int slot) => _slotAspects[slot];
}
