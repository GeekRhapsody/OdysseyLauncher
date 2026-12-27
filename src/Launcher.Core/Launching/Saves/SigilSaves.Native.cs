using System.Runtime.InteropServices;
using System.Text;
using Launcher.Core.Platform;

namespace Launcher.Core.Launching.Saves;

// The calls into sigil: each request's memory, and what comes back copied out of sigil's. sigil's own save folder reads and
// writes the files: a restore writes temporary files beside them, reads those back, and only then swaps them all in.
public static unsafe partial class SigilSaves
{
    /// <summary>One request's strings and arrays, in memory sigil may read until it's done.</summary>
    private sealed class Memory : IDisposable
    {
        private readonly List<nint> _blocks = [];

        public byte* Bytes(ReadOnlySpan<byte> value, int extra = 0)
        {
            var block = (byte*)NativeMemory.AllocZeroed((nuint)(value.Length + extra + 1));
            _blocks.Add((nint)block);
            value.CopyTo(new Span<byte>(block, value.Length));
            return block;
        }

        public byte* Text(string value) => Bytes(Encoding.UTF8.GetBytes(value), 1);

        /// <summary>The strings' array; never null, as sigil refuses a null listing with no files in it.</summary>
        public byte** Texts(IReadOnlyCollection<string> values)
        {
            var array = (byte**)Bytes(new byte[values.Count * sizeof(byte*)]);
            var i = 0;
            foreach (var value in values)
            {
                array[i++] = Text(value);
            }

            return array;
        }

        public void Dispose() => _blocks.ForEach(b => NativeMemory.Free((void*)b));
    }

    private static RomFacts ReadFacts(SigilGame game)
    {
        var platform = game.Platform switch
        {
            GameBoy => SigilNativeMethods.PlatformGb,
            GameBoyColor => SigilNativeMethods.PlatformGbc,
            GameBoyAdvance => SigilNativeMethods.PlatformGba,
            Saturn => SigilNativeMethods.PlatformSaturn,
            Ps3 => SigilNativeMethods.PlatformPs3,
            Xbox360 => SigilNativeMethods.PlatformXbox360,
            Dreamcast => SigilNativeMethods.PlatformDreamcast,
            _ => SigilNativeMethods.PlatformSegaCd,
        };
        SigilNativeMethods.GameResult* discs = null;
        nuint count = 0;
        var error = SigilNativeMethods.ExtractDiscs(game.RomPath, platform, null, &discs, &count);
        try
        {
            if (error != SigilNativeMethods.Ok || count == 0)
            {
                return new RomFacts(null, []);
            }

            var ids = new List<string>();
            for (nuint i = 0; i < count; i++)
            {
                ids.AddRange([Text(discs[i].TitleId, 32), Text(discs[i].RawSerial, 32)]);
            }

            return new RomFacts(discs[0].Features, [.. ids.Where(id => id.Length > 0).Distinct(StringComparer.Ordinal)]);
        }
        finally
        {
            SigilNativeMethods.FreeDiscs(discs);
        }
    }

    /// <summary>The game's save out of <paramref name="files"/>; null when they can't hold one.</summary>
    /// <param name="features">The cartridge's features when they're known already, as for a save just put in place.</param>
    private static SigilUnit? Gather(string folder, SigilGame game, List<string> files, byte[]? state, uint? features = null)
    {
        if (files.Count == 0)
        {
            return null;
        }

        using var memory = new Memory();
        var request = Request(memory, folder, game, files, features ?? Features(folder, game, arriving: false, clockArrived: false), state);
        return Run(folder, &request, $"{Stem(game)}'s save couldn't be read", (SigilNativeMethods.SyncRequest* r, SigilNativeMethods.SyncResult** o) => SigilNativeMethods.Collect(r, o), UnitOf);
    }

    /// <summary>Puts <paramref name="bytes"/> in the core's files: the save's fingerprint, whether it's one raw file, and sigil's state.</summary>
    private static (string Identity, bool Single, byte[]? State) Put(
        string folder, SigilGame game, List<string> files, uint features, byte[]? state, byte[] bytes, string? storedName)
    {
        using var memory = new Memory();
        var request = Request(memory, folder, game, files, features, state);
        request.OverwriteLocal = 1;
        request.UnitName = storedName is null ? null : memory.Text(storedName);
        var unit = (nint)memory.Bytes(bytes);
        return Run(folder, &request, $"The server's save of {Stem(game)} couldn't be put in place, so it wasn't used",
            (SigilNativeMethods.SyncRequest* r, SigilNativeMethods.SyncResult** o) => SigilNativeMethods.Restore(r, (byte*)unit, (nuint)bytes.Length, o),
            r => (Text(r->IdentityHash, 33), r->Shape == SigilNativeMethods.ShapeSingle, Copy(r->State, r->StateLength)));
    }

    private delegate int Call(SigilNativeMethods.SyncRequest* request, SigilNativeMethods.SyncResult** result);

    private delegate T Take<T>(SigilNativeMethods.SyncResult* result);

    /// <summary>One call on the folder's files, its result taken before sigil frees it.</summary>
    /// <exception cref="SaveFileException">sigil refused: why, and the file or save it names.</exception>
    private static T Run<T>(string folder, SigilNativeMethods.SyncRequest* request, string failed, Call call, Take<T> take)
    {
        void* root = null;
        SigilNativeMethods.SyncResult* result = null;
        try
        {
            var error = SigilNativeMethods.OpenFolder(folder, request, &root);
            if (error == SigilNativeMethods.Ok)
            {
                error = call(request, &result);
            }

            if (error != SigilNativeMethods.Ok || result is null)
            {
                var problem = result is null ? string.Empty : Text(result->Problem, 512).ReplaceLineEndings(", ");
                throw new SaveFileException($"{failed} ({SigilNativeMethods.Error(error)}{(problem.Length > 0 ? ": " + problem : string.Empty)}).");
            }

            return take(result);
        }
        finally
        {
            SigilNativeMethods.FreeResult(result);
            SigilNativeMethods.FreeFolder(root);
        }
    }

    private static SigilNativeMethods.SyncRequest Request(Memory memory, string folder, SigilGame game, List<string> files, uint features, byte[]? state)
    {
        var options = OptionsOf(game, files);
        var pairs = (SigilNativeMethods.SaveOption*)memory.Bytes(new byte[options.Count * sizeof(SigilNativeMethods.SaveOption)]);
        var at = 0;
        foreach (var (key, value) in options)
        {
            pairs[at++] = new SigilNativeMethods.SaveOption { Key = memory.Text(key), Value = memory.Text(value) };
        }

        IReadOnlyList<string> ids = game.SharesFile ? FactsOf(game).Ids : game.SaveId is { } id ? [id] : [];
        string[] listing = [.. files, .. EmptyFolders(folder, game)];
        var claimed = Claimed(folder, game);
        return new SigilNativeMethods.SyncRequest
        {
            StructVersion = SigilNativeMethods.SyncRequestVersion,
            Save = new SigilNativeMethods.SaveRequest
            {
                StructVersion = SigilNativeMethods.SaveRequestVersion,
                Layout = memory.Text(game.Layout),
                Platform = memory.Text(game.Platform),

                // Its name alone matters, and RetroArch's saves take it up to its last dot.
                ContentPath = memory.Text(Stem(game) + ".rom"),
                Features = features,
                Options = pairs,
                OptionCount = (nuint)options.Count,
                Listing = memory.Texts(listing),
                ListingCount = (nuint)listing.Length,
                Result = game.NeedsId ? Known(memory, game) : null,

                // Any name but the folder's own path: sigil looks for the emulator's folders in it, and a save root under
                // a folder called "content" would be taken for Xenia's.
                RootPath = memory.Text("saves"),
                Profile = game.User is { } user ? memory.Text(user) : null,
            },
            GameIds = memory.Texts(ids),
            GameIdCount = (nuint)ids.Count,
            State = state is null ? null : memory.Bytes(state),
            StateLength = (nuint)(state?.Length ?? 0),
            Claimed = memory.Texts(claimed),
            ClaimedCount = (nuint)claimed.Length,
        };
    }

    /// <summary>What sigil would read of a game whose files its id names, from that id.</summary>
    private static SigilNativeMethods.GameResult* Known(Memory memory, SigilGame game)
    {
        var known = (SigilNativeMethods.GameResult*)memory.Bytes(new byte[sizeof(SigilNativeMethods.GameResult)]);
        known->StructVersion = SigilNativeMethods.GameResultVersion;
        (known->Platform, known->Usage) = game.Platform switch
        {
            Ps3 => (SigilNativeMethods.PlatformPs3, SigilNativeMethods.UsageFolderPrefix),
            Dreamcast => (SigilNativeMethods.PlatformDreamcast, SigilNativeMethods.UsageFilePrefix),
            _ => (SigilNativeMethods.PlatformXbox360, SigilNativeMethods.UsageFolderExact),
        };
        var id = Encoding.ASCII.GetBytes(game.SaveId!);
        id.CopyTo(new Span<byte>(known->TitleId, 31));
        id.CopyTo(new Span<byte>(known->SaveId, 31));
        return known;
    }

    private static SigilUnit UnitOf(SigilNativeMethods.SyncResult* result)
    {
        var unowned = new List<string>();
        for (nuint i = 0; i < result->UnownedCount; i++)
        {
            unowned.Add(Text(result->Unowned + (i * SigilNativeMethods.CardNameLength), SigilNativeMethods.CardNameLength));
        }

        return new SigilUnit(Copy(result->Data, result->Length) ?? [], Text(result->Artifact, 256), Text(result->ContentHash, 33), Text(result->IdentityHash, 33))
        {
            State = Copy(result->State, result->StateLength), Unowned = unowned, UnownedChanged = (int)result->UnownedChanged,
        };
    }

    private static string Text(byte* text, int capacity)
    {
        var bytes = new ReadOnlySpan<byte>(text, capacity);
        var end = bytes.IndexOf((byte)0);
        return Encoding.UTF8.GetString(end < 0 ? bytes : bytes[..end]);
    }

    private static byte[]? Copy(byte* data, nuint length) => data is null ? null : new ReadOnlySpan<byte>(data, checked((int)length)).ToArray();
}
