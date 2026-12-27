using System.Runtime.InteropServices;
using Launcher.Core.Platform.Linux;

namespace Launcher.Core.Platform;

/// <summary>
/// The calls the launcher makes to RomM's sigil 2.2.0 (<c>include/sigil.h</c>), on Windows the release's
/// <c>sigil.dll</c> beside Launcher.Core, on Linux the AppImage's own build (<see cref="BundledLibraries"/>): call
/// <see cref="Load"/> first. Every path is UTF-8. Its structs are laid out as C's: every field up to the last one read.
/// </summary>
internal static unsafe partial class SigilNativeMethods
{
    public const int Ok = 0;

    public const int PlatformPs3 = 10;
    public const int PlatformXbox360 = 11;
    public const int PlatformDreamcast = 12;
    public const int PlatformGb = 14;
    public const int PlatformGbc = 15;
    public const int PlatformGba = 18;
    public const int PlatformSaturn = 19;
    public const int PlatformSegaCd = 20;

    /// <summary>The ROM's cartridge has a clock (<c>SIGIL_FEATURE_RTC</c>).</summary>
    public const uint FeatureClock = 1;

    /// <summary>How a game's id names its saves: a folder exactly, or what its folders' or files' names start with (<c>sigil_usage</c>).</summary>
    public const int UsageFolderExact = 0;

    public const int UsageFolderPrefix = 1;

    public const int UsageFilePrefix = 3;

    /// <summary>A unit that's one raw file (<c>SIGIL_SAVE_SHAPE_SINGLE</c>).</summary>
    public const int ShapeSingle = 1;

    public const uint SyncRequestVersion = 5;
    public const uint SaveRequestVersion = 1;
    public const uint GameResultVersion = 7;

    /// <summary>
    /// <c>sigil.dll</c> on Windows, beside Launcher.Core or in <see cref="EditorFolder"/>; <see cref="BundledLibraries"/>
    /// resolves it on Linux.
    /// </summary>
    internal const string Library = "sigil";

    /// <summary>Where a run from Godot's editor finds it, as Godot then loads Launcher.Core from memory and nothing is beside it; null otherwise.</summary>
    internal static string? EditorFolder { get; set; }

    private static readonly Lazy<string?> Loading = new(LoadOnce);

    /// <summary>Loads the library once; null, or why it can't be. Does file I/O.</summary>
    public static string? Load() => Loading.Value;

    private static string? LoadOnce()
    {
        if (OperatingSystem.IsLinux() && BundledLibraries.Load(BundledLibraries.Sigil) is { } missing)
        {
            return missing;
        }

        if (OperatingSystem.IsWindows() && EditorFolder is { } folder)
        {
            NativeLibrary.SetDllImportResolver(typeof(SigilNativeMethods).Assembly, (name, _, _) =>
                name == Library && NativeLibrary.TryLoad(Path.Combine(folder, Library + ".dll"), out var handle) ? handle : 0);
        }

        try
        {
            VersionNative();
            return null;
        }
        catch (Exception e) when (e is DllNotFoundException or EntryPointNotFoundException or BadImageFormatException)
        {
            return $"the sigil library couldn't be loaded ({e.Message.ReplaceLineEndings(" ").TrimEnd('.')})";
        }
    }

    [LibraryImport(Library, EntryPoint = "sigil_version")]
    private static partial byte* VersionNative();

    [LibraryImport(Library, EntryPoint = "sigil_strerror")]
    private static partial byte* ErrorNative(int code);

    public static string Version() => Marshal.PtrToStringUTF8((nint)VersionNative()) ?? string.Empty;

    public static string Error(int code) => Marshal.PtrToStringUTF8((nint)ErrorNative(code)) ?? string.Empty;

    [LibraryImport(Library, EntryPoint = "sigil_extract_discs", StringMarshalling = StringMarshalling.Utf8)]
    public static partial int ExtractDiscs(string path, int platform, void* options, GameResult** results, nuint* count);

    [LibraryImport(Library, EntryPoint = "sigil_discs_free")]
    public static partial void FreeDiscs(GameResult* results);

    [LibraryImport(Library, EntryPoint = "sigil_sync_folder_open", StringMarshalling = StringMarshalling.Utf8)]
    public static partial int OpenFolder(string root, SyncRequest* request, void** folder);

    [LibraryImport(Library, EntryPoint = "sigil_save_folder_free")]
    public static partial void FreeFolder(void* folder);

    [LibraryImport(Library, EntryPoint = "sigil_collect")]
    public static partial int Collect(SyncRequest* request, SyncResult** result);

    [LibraryImport(Library, EntryPoint = "sigil_restore")]
    public static partial int Restore(SyncRequest* request, byte* unit, nuint length, SyncResult** result);

    [LibraryImport(Library, EntryPoint = "sigil_sync_result_free")]
    public static partial void FreeResult(SyncResult* result);

    [LibraryImport(Library, EntryPoint = "sigil_io_open_file", StringMarshalling = StringMarshalling.Utf8)]
    public static partial void* OpenFile(string path);

    [LibraryImport(Library, EntryPoint = "sigil_io_close")]
    public static partial void CloseFile(void* file);

    [LibraryImport(Library, EntryPoint = "sigil_card_list")]
    public static partial int ListCard(void* file, CardListing** listing);

    [LibraryImport(Library, EntryPoint = "sigil_card_listing_free")]
    public static partial void FreeListing(CardListing* listing);

    /// <summary><c>sigil_card_listing</c>, up to the last field read: sigil allocates and frees it.</summary>
    [StructLayout(LayoutKind.Sequential)]
    public struct CardListing
    {
        public uint StructVersion;
        public int Format;
        public uint TotalBlocks;
        public uint FreeBlocks;
        public uint FreeSlots;
        public uint CorruptCount;
        public CardEntry* Entries;
        public nuint EntryCount;
    }

    /// <summary><c>sigil_card_entry</c>.</summary>
    [StructLayout(LayoutKind.Sequential)]
    public struct CardEntry
    {
        public fixed byte Name[CardNameLength];
        public fixed byte OwnerId[16];
        public uint Blocks;
        public uint FirstBlock;
    }

    /// <summary><c>sigil_result</c>, whole, as <see cref="ExtractDiscs"/> gives an array of them.</summary>
    [StructLayout(LayoutKind.Sequential)]
    public struct GameResult
    {
        public uint StructVersion;
        public fixed byte TitleId[32];
        public fixed byte RawSerial[32];
        public fixed byte SaveId[32];
        public int Platform;
        public int Source;
        public int Usage;
        public int Experimental;
        public int SwitchContentType;
        public uint TitleVersion;
        public uint Features;
        public fixed byte N64Header[24];
        public fixed byte N64Md5[33];
        public fixed byte N64Md5N64[33];
        public fixed byte N64Sha256[65];
        public fixed byte N64Gopher64Name[24];
        public fixed byte XboxSignatureKey[33];
        public fixed byte HeaderTitle[129];
        public uint GenesisRamType;
        public uint GenesisRamStart;
        public uint GenesisRamEnd;
        public uint DiscNumber;
        public uint DiscCount;
    }

    /// <summary><c>sigil_save_option</c>.</summary>
    [StructLayout(LayoutKind.Sequential)]
    public struct SaveOption
    {
        public byte* Key;
        public byte* Value;
    }

    /// <summary><c>sigil_save_request</c>.</summary>
    [StructLayout(LayoutKind.Sequential)]
    public struct SaveRequest
    {
        public uint StructVersion;
        public byte* Layout;
        public byte* Platform;
        public byte* ContentPath;
        public GameResult* Result;
        public uint Features;
        public SaveOption* Options;
        public nuint OptionCount;
        public byte** Listing;
        public nuint ListingCount;
        public void* Open;
        public void* OpenContext;
        public byte* RootPath;
        public byte* Profile;
        public byte* N64GoodName;
    }

    /// <summary><c>sigil_sync_request</c>; <see cref="OpenFolder"/> fills its callbacks.</summary>
    [StructLayout(LayoutKind.Sequential)]
    public struct SyncRequest
    {
        public uint StructVersion;
        public SaveRequest Save;
        public byte** GameIds;
        public nuint GameIdCount;
        public byte* State;
        public nuint StateLength;
        public int OverwriteLocal;
        public void* Write;
        public void* WriteContext;
        public byte** Claimed;
        public nuint ClaimedCount;
        public void* Remove;
        public void* Companions;
        public nuint CompanionCount;
        public int Repair;
        public void* WriteAt;
        public void* WriteFrom;
        public byte* UnitName;
        public void* Rename;
        public void* MakeDir;
    }

    /// <summary><c>sigil_sync_result</c>, up to the last field read: sigil allocates and frees it.</summary>
    [StructLayout(LayoutKind.Sequential)]
    public struct SyncResult
    {
        public uint StructVersion;
        public fixed byte Artifact[256];
        public int Shape;
        public byte* Data;
        public nuint Length;
        public fixed byte ContentHash[33];
        public fixed byte IdentityHash[33];
        public int Changed;
        public int Conflict;
        public byte* State;
        public nuint StateLength;
        public byte* Unowned;
        public nuint UnownedCount;
        public int RestoreAgain;
        public fixed byte Problem[512];
        public uint BlocksShort;
        public void* Profiles;
        public nuint ProfileCount;
        public fixed byte Profile[64];
        public void* Alternates;
        public nuint AlternateCount;
        public int HardcoreMarker;
        public nuint UnownedChanged;
    }

    /// <summary>The length of each name in <see cref="SyncResult.Unowned"/> and <see cref="CardEntry.Name"/> (<c>SIGIL_CARD_NAME_MAX</c>).</summary>
    public const int CardNameLength = 64;
}
