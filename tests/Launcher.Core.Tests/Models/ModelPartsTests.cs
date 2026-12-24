using System.Numerics;
using System.Text.Json.Nodes;
using Launcher.Core.Models;
using Launcher.Core.Tests.Theming;

namespace Launcher.Core.Tests.Models;

/// <summary>Which parts of a model its clips move (A7, "Moving parts").</summary>
public sealed class ModelPartsTests
{
    private static readonly float[] Times = [0, 1];

    private static int Quad(GltfBuilder builder) => builder.AddMesh("quad",
        [new GltfPrimitive([Vector3.Zero, Vector3.UnitX, Vector3.UnitY], [Vector3.UnitZ, Vector3.UnitZ, Vector3.UnitZ], null, [0, 1, 2], -1)]);

    private static GltfChannel Turns(int node) => new(node, "rotation", Times, [0, 0, 0, 1, 0, 1, 0, 0]);

    private static GltfChannel Scales(int node, Vector3 from, Vector3 to) => new(node, "scale", Times, [from.X, from.Y, from.Z, to.X, to.Y, to.Z]);

    [Fact]
    public void A_part_is_a_node_a_clip_moves_and_the_still_meshes_under_it()
    {
        var builder = new GltfBuilder();
        var mesh = Quad(builder);
        var root = builder.AddNode("root");
        var body = builder.AddNode("body", mesh, parent: root);
        var lid = builder.AddNode("lid", parent: root);
        var glass = builder.AddNode("glass", mesh, parent: lid);
        var hinge = builder.AddNode("hinge", mesh, parent: lid);
        var disc = builder.AddNode("disc", mesh, parent: glass);
        builder.AddAnimation("Focused.001", [Turns(lid), Turns(disc)]);

        var parts = ModelParts.Read(builder.Build());

        Assert.NotNull(parts);
        Assert.Equal([new ModelPart(lid, false), new ModelPart(disc, false)], parts.Parts);
        Assert.Equal([0, 0, 0, 1, 1, 2], new[] { root, body, lid, glass, hinge, disc }.Select(parts.PartOf));
    }

    [Fact]
    public void A_part_a_clip_grows_from_nothing_is_hidden_at_rest_and_known_by_its_largest_size()
    {
        var builder = new GltfBuilder();
        var mesh = Quad(builder);
        var tiny = new Vector3(0.001f);
        var root = builder.AddNode("root", scale: new Vector3(0.0005f));
        var screen = builder.AddNode("screen", mesh, scale: tiny, parent: root);
        var glow = builder.AddNode("glow", mesh, parent: screen);
        var cartridge = builder.AddNode("cartridge", mesh, parent: root);
        builder.AddAnimation("focused", [Scales(screen, tiny, new Vector3(1.15f)), Turns(glow), Turns(cartridge)]);
        builder.AddAnimation("launch", [Scales(screen, new Vector3(1.05f), new Vector3(0.5f))]);

        var parts = ModelParts.Read(builder.Build());

        // The root is small too, being built in millimetres, but no clip makes it any bigger.
        Assert.NotNull(parts);
        Assert.Equal([new ModelPart(screen, true), new ModelPart(glow, true), new ModelPart(cartridge, false)], parts.Parts);
        Assert.Equal(new Vector3(1.15f), parts.ShownScale(screen));
        Assert.Null(parts.ShownScale(root));
        Assert.Null(parts.ShownScale(cartridge));
    }

    [Fact]
    public void A_part_no_clip_ever_shows_keeps_the_size_it_was_made_at()
    {
        var builder = new GltfBuilder();
        var node = builder.AddNode("ghost", Quad(builder), scale: Vector3.Zero);
        builder.AddAnimation("focused", [Scales(node, Vector3.Zero, Vector3.Zero)]);

        var parts = ModelParts.Read(builder.Build());

        Assert.NotNull(parts);
        Assert.Equal(Vector3.One, parts.ShownScale(node));
    }

    [Fact]
    public void A_part_squashed_flat_at_rest_isnt_the_shaders_to_move()
    {
        var builder = new GltfBuilder();
        var node = builder.AddNode("flap", Quad(builder), scale: new Vector3(1, 0.001f, 1));
        builder.AddAnimation("focused", [Scales(node, new Vector3(1, 0.001f, 1), Vector3.One)]);

        Assert.Null(ModelParts.Read(builder.Build()));
    }

    [Theory]
    [InlineData("idle")]
    [InlineData("wave")]
    [InlineData(null)]
    public void Only_a_focused_or_launch_clip_on_its_own_makes_parts(string? clip)
    {
        var builder = new GltfBuilder();
        var node = builder.AddNode("lid", Quad(builder));
        if (clip is not null)
        {
            builder.AddAnimation(clip, [Turns(node)]);
        }

        if (clip == "idle")
        {
            builder.AddAnimation("focused", [Turns(node)]);
        }

        Assert.Null(ModelParts.Read(builder.Build()));
    }

    [Fact]
    public void A_model_that_bends_has_none()
    {
        var builder = new GltfBuilder();
        var node = builder.AddNode("body", Quad(builder));
        builder.AddAnimation("focused", [Turns(node)]);
        var skinned = builder.Build();
        skinned.Json["nodes"]![node]!["skin"] = 0;
        var shaped = builder.Build();
        shaped.Json["meshes"]![0]!["primitives"]![0]!["targets"] = new JsonArray(new JsonObject());

        Assert.NotNull(ModelParts.Read(builder.Build()));
        Assert.Null(ModelParts.Read(skinned));
        Assert.Null(ModelParts.Read(shaped));
    }

    [Theory]
    [InlineData(ModelParts.Max, true)]
    [InlineData(ModelParts.Max + 1, false)]
    public void It_has_as_many_as_the_shader_can_move_or_none(int count, bool readable)
    {
        var builder = new GltfBuilder();
        var mesh = Quad(builder);
        var nodes = Enumerable.Range(0, count).Select(i => builder.AddNode($"part{i}", mesh)).ToArray();
        builder.AddAnimation("focused", [.. nodes.Select(Turns)]);

        Assert.Equal(readable, ModelParts.Read(builder.Build())?.Parts.Count == count);
    }

    [Theory]
    [InlineData("a node that doesn't exist")]
    [InlineData("a scale that runs past its data")]
    [InlineData("nodes in a loop")]
    public void A_broken_file_has_none_and_never_throws(string how)
    {
        var builder = new GltfBuilder();
        var node = builder.AddNode("lid", Quad(builder));
        builder.AddAnimation("focused", [Scales(node, Vector3.One, Vector3.One)]);
        var file = builder.Build();
        switch (how)
        {
            case "a node that doesn't exist":
                file.Json["animations"]![0]!["channels"]![0]!["target"]!["node"] = 99;
                break;
            case "a scale that runs past its data":
                file.Json["accessors"]!.AsArray()[^1]!["count"] = 1000;
                break;
            default:
                file.Json["animations"]![0]!["name"] = "wave";
                file.Json["nodes"]![0]!["children"] = new JsonArray(0);
                break;
        }

        Assert.Null(ModelParts.Read(file));
    }

    /// <summary>The models that are most of a big theme's memory: none may fall back to a mesh a part unnoticed.</summary>
    [Fact]
    public void The_shader_can_move_every_built_in_models_parts()
    {
        var animated = 0;
        foreach (var path in Directory.EnumerateFiles(ThemeFixtures.BuiltInThemesFolder, "*.glb", SearchOption.AllDirectories))
        {
            Assert.True(GlbFile.TryRead(File.ReadAllBytes(path), out var file, out var error), $"{path}: {error}");
            if (file!.Json["animations"] is JsonArray { Count: > 0 })
            {
                animated++;
                Assert.True(ModelParts.Read(file) is not null, $"{path}'s parts can't be moved by the item shader.");
            }
        }

        Assert.True(animated > 150, $"Only {animated} built-in models have clips.");
    }
}
