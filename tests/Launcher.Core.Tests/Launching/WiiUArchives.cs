using System.Buffers.Binary;
using System.Text;

namespace Launcher.Core.Tests.Launching;

/// <summary>Made-up <c>.wua</c> files (R11): a ZArchive's file list and footer, its compressed data left as filler.</summary>
internal static class WiiUArchives
{
    /// <summary>A ZArchive with these top folders, each with no children, and a file beside them.</summary>
    public static byte[] Wua(params string[] folders)
    {
        var names = new MemoryStream();
        var tree = new MemoryStream();
        Entry(tree, 0x7FFFFFFF, 1, (uint)folders.Length + 1);
        Entry(tree, 0x80000000 | Name(names, "readme.txt"), 0, 0);
        foreach (var folder in folders)
        {
            Entry(tree, Name(names, folder), 0, 0);
        }

        const int Data = 0x100;
        var footer = new byte[0x90];
        BinaryPrimitives.WriteInt64BigEndian(footer.AsSpan(0x20), Data);
        BinaryPrimitives.WriteInt64BigEndian(footer.AsSpan(0x28), names.Length);
        BinaryPrimitives.WriteInt64BigEndian(footer.AsSpan(0x30), Data + names.Length);
        BinaryPrimitives.WriteInt64BigEndian(footer.AsSpan(0x38), tree.Length);
        BinaryPrimitives.WriteUInt32BigEndian(footer.AsSpan(0x88), 0x61BF3A01);
        BinaryPrimitives.WriteUInt32BigEndian(footer.AsSpan(0x8C), 0x169F52D6);
        return [.. new byte[Data], .. names.ToArray(), .. tree.ToArray(), .. footer];
    }

    private static uint Name(MemoryStream names, string name)
    {
        var at = (uint)names.Position;
        names.WriteByte((byte)name.Length);
        names.Write(Encoding.UTF8.GetBytes(name));
        return at;
    }

    private static void Entry(MemoryStream tree, uint name, uint first, uint count)
    {
        var entry = new byte[16];
        BinaryPrimitives.WriteUInt32BigEndian(entry, name);
        BinaryPrimitives.WriteUInt32BigEndian(entry.AsSpan(4), first);
        BinaryPrimitives.WriteUInt32BigEndian(entry.AsSpan(8), count);
        tree.Write(entry);
    }
}
