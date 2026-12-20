using System.IO.Compression;
using System.Security.Cryptography;
using System.Text;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Launching;

/// <summary>A file that is a zip, hashed as RomM 5.5.2 hashes it (R6; docs/romm-api.md, "PS2").</summary>
public sealed class ZipContentsTests
{
    private static byte[] Fixture(string name) => File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, "Romm", "Fixtures", "states", name));

    private static string Md5(byte[] bytes) => Convert.ToHexStringLower(MD5.HashData(bytes));

    /// <summary>The probe's made-up states, and the <c>content_hash</c> RomM gave each (its entries stored; one zstd-compressed).</summary>
    [Theory]
    [InlineData("romm-stored.p2s", "0ab1ac8b149017d3c8af23350c2cead2")]
    [InlineData("romm-zstd.p2s", "56092a6d92ca3ddaed7cfc8ad82e9094")]
    public void A_state_is_hashed_as_RomM_hashed_it(string name, string romm) => Assert.Equal(romm, SaveFiles.HashOf(Fixture(name), zipped: false));

    [Fact]
    public void A_zip_s_hash_is_its_files_decompressed_bytes_by_name()
    {
        var state = Pcsx2States.State(7, zstd: true);
        string[] lines =
        [
            $"PCSX2 Savestate Version.id:{Md5([0x00, 0x00, 0x53, 0x9A])}",
            $"Screenshot.png:{Md5(Pcsx2States.Screenshot)}",
            $"eeMemory.bin:{Md5(Pcsx2States.Memory(7))}",
        ];

        Assert.Equal(Md5(Encoding.UTF8.GetBytes(string.Join('\n', lines))), SaveFiles.HashOf(state, zipped: false));
        Assert.NotEqual(Md5(state), SaveFiles.HashOf(state, zipped: false));
    }

    [Fact]
    public void A_deflated_zip_hashes_as_NET_reads_it_and_its_folders_are_left_out()
    {
        using var bytes = new MemoryStream();
        using (var zip = new ZipArchive(bytes, ZipArchiveMode.Create, leaveOpen: true))
        {
            zip.CreateEntry("folder/");
            using (var writer = new StreamWriter(zip.CreateEntry("folder/b.bin", CompressionLevel.Optimal).Open()))
            {
                writer.Write(new string('b', 5000));
            }

            using (var writer = new StreamWriter(zip.CreateEntry("a.bin", CompressionLevel.Optimal).Open()))
            {
                writer.Write("a");
            }
        }

        var expected = Md5(Encoding.UTF8.GetBytes($"a.bin:{Md5("a"u8.ToArray())}\nfolder/b.bin:{Md5(Encoding.UTF8.GetBytes(new string('b', 5000)))}"));
        Assert.Equal(expected, SaveFiles.HashOf(bytes.ToArray(), zipped: false));
    }

    [Fact]
    public void Bytes_that_aren_t_a_zip_from_their_first_byte_are_hashed_whole()
    {
        var state = Pcsx2States.State(1);
        byte[] prefixed = [.. "RASTATE"u8, .. state];

        Assert.Equal(Md5("not a zip"u8.ToArray()), SaveFiles.HashOf("not a zip"u8.ToArray(), zipped: false));
        Assert.Equal(Md5(prefixed), SaveFiles.HashOf(prefixed, zipped: false));
    }

    [Fact]
    public void A_state_s_screenshot_is_read_out_of_it()
    {
        using var state = new MemoryStream(Pcsx2States.State(1));
        using var bare = new MemoryStream(Pcsx2States.State(1, screenshot: false));

        Assert.Equal(Pcsx2States.Screenshot, ZipContents.Read(state, "Screenshot.png", 1024));
        Assert.Null(ZipContents.Read(state, "Screenshot.png", 4));
        Assert.Null(ZipContents.Read(bare, "Screenshot.png", 1024));
    }

    [Fact]
    public void A_corrupt_zstd_entry_is_invalid_data()
    {
        var state = Pcsx2States.State(1, zstd: true);
        var at = state.AsSpan().IndexOf("eeMemory.bin"u8) + "eeMemory.bin".Length;
        state[at + 6] ^= 0xFF;

        Assert.Throws<InvalidDataException>(() => SaveFiles.HashOf(state, zipped: false));
    }
}
