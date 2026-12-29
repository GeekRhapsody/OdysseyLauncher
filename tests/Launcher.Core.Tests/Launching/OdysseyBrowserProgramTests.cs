using System.Diagnostics;
using System.Net;
using System.Net.Sockets;
using System.Reflection;
using System.Text;
using Launcher.Browser;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Launching;

/// <summary>A real browser is slow to start on a busy computer, so its tests run after the parallel ones.</summary>
[CollectionDefinition(nameof(BrowserProgramCollection), DisableParallelization = true)]
public sealed class BrowserProgramCollection;

/// <summary><c>OdysseyBrowser.exe</c> itself, playing a made-up page out of sight.</summary>
[Collection(nameof(BrowserProgramCollection))]
public sealed class OdysseyBrowserProgramTests : IDisposable
{
    private readonly TempDir _dir = new();

    private static string Program => Path.Combine(
        Path.GetFullPath(typeof(OdysseyBrowserProgramTests).Assembly.GetCustomAttributes<AssemblyMetadataAttribute>().Single(a => a.Key == "BrowserDir").Value!),
        "OdysseyBrowser.exe");

    public void Dispose() => _dir.Dispose();

    /// <summary>
    /// The whole thing out of sight: a page whose game is in a frame of another origin and has one size. Its button is
    /// pressed, the game is shown alone and zoomed, the pad's cursor clicks in it, and the pad quits.
    /// </summary>
    [Fact]
    public async Task It_starts_a_page_s_game_fits_it_clicks_in_it_and_quits_by_the_pad()
    {
        Assert.SkipUnless(OperatingSystem.IsWindows(), "A Windows program.");
        using var pages = new Pages();
        var log = _dir.Combine("logs", "browser.log");

        // Played once the game is fitted: the cursor on, a click in the window's middle, the cursor off, and out.
        var exitCode = await Run(
            $"http://localhost:{pages.Port}/", $"--profile={_dir.Combine("profile")}", $"--log={log}", "--offscreen=1280x720",
            "--pad-script=wait:1000;view+r3:100;wait:300;a:100;wait:1000;view+r3:100;wait:200;view+menu:1200");

        Assert.SkipWhen(exitCode == ExitCode.NoWebView2, "WebView2 isn't on this computer.");
        var said = await File.ReadAllTextAsync(log, TestContext.Current.CancellationToken);
        Assert.True(exitCode == ExitCode.Quit, said);
        foreach (var step in new[] { "pressing \"Run game\"", "fitted 640x360, zoom 2.00", "Quit, asked by the pad" })
        {
            Assert.True(said.Contains(step, StringComparison.Ordinal), $"Not in the log: {step}\n{said}");
        }

        Assert.Equal("320,180", pages.Clicked); // the canvas's middle, by the game's own measure, in spite of the zoom
    }

    /// <summary>A game's own options: the page left as it is, and the cursor on without a button.</summary>
    [Fact]
    public async Task It_can_show_the_whole_page_with_the_cursor_on_from_the_start()
    {
        Assert.SkipUnless(OperatingSystem.IsWindows(), "A Windows program.");
        using var pages = new Pages();
        var log = _dir.Combine("logs", "browser.log");

        var exitCode = await Run(
            $"http://localhost:{pages.Port}/", $"--profile={_dir.Combine("profile")}", $"--log={log}", "--offscreen=1280x720", "--whole-page", "--cursor",
            "--pad-script=wait:500;a:100;wait:500;view+r3:100;wait:200;view+menu:1200");

        Assert.SkipWhen(exitCode == ExitCode.NoWebView2, "WebView2 isn't on this computer.");
        var said = await File.ReadAllTextAsync(log, TestContext.Current.CancellationToken);
        Assert.DoesNotContain("pressing", said, StringComparison.Ordinal);
        string[] steps = ["showing the whole page", "Cursor on", "left down at 640,360", "Cursor off", "Quit, asked by the pad"];
        Assert.True(steps.Select(s => said.IndexOf(s, StringComparison.Ordinal)).Aggregate((-1, true), (last, at) => (at, last.Item2 && at > last.Item1)).Item2, said);
    }

    /// <summary>
    /// As it's really played, its window in front with the keyboard focus: closing the page gives the focus back to the
    /// window, which mustn't pass it to the page that's gone (2026-12-28: every quit ended in a crash).
    /// </summary>
    [Fact]
    public async Task It_quits_cleanly_with_the_focus_in_the_game()
    {
        Assert.SkipUnless(OperatingSystem.IsWindows(), "A Windows program.");
        using var pages = new Pages();
        using var desktop = new HiddenDesktop();
        var log = _dir.Combine("logs", "browser.log");

        using var browser = desktop.Start(Program, $"http://localhost:{pages.Port}/", $"--profile={_dir.Combine("profile")}", $"--log={log}");
        for (var i = 0; i < 300 && !browser.HasExited && !(await ReadLog(log)).Contains("fitted 640x360", StringComparison.Ordinal); i++)
        {
            await Task.Delay(100, TestContext.Current.CancellationToken);
        }

        desktop.Close("OdysseyBrowser");
        var exitCode = await ExitCodeOf(browser);

        Assert.SkipWhen(exitCode == ExitCode.NoWebView2, "WebView2 isn't on this computer.");
        var said = await File.ReadAllTextAsync(log, TestContext.Current.CancellationToken);
        Assert.Contains("Quit, asked by Windows", said, StringComparison.Ordinal);
        Assert.True(exitCode == ExitCode.Quit, $"Exit code {exitCode}\n{said}");
    }

    [Fact]
    public async Task It_says_by_its_exit_code_why_it_couldn_t_start()
    {
        Assert.SkipUnless(OperatingSystem.IsWindows(), "A Windows program.");
        string[] places = [$"--profile={_dir.Combine("profile")}", $"--log={_dir.Combine("browser.log")}", "--offscreen=320x200"];

        Assert.Equal(ExitCode.BadArguments, await Run(["steam://rungameid/10", .. places]));
        Assert.Equal(ExitCode.NoWebView2, await Run(["https://localhost/", .. places], ("WEBVIEW2_BROWSER_EXECUTABLE_FOLDER", _dir.Combine("nothing"))));
    }

    private static Task<int> Run(params string[] arguments) => Run(arguments, []);

    private static async Task<int> Run(string[] arguments, params (string Name, string Value)[] environment)
    {
        var start = new ProcessStartInfo(Program);
        foreach (var argument in arguments)
        {
            start.ArgumentList.Add(argument);
        }

        foreach (var (name, value) in environment)
        {
            start.Environment[name] = value;
        }

        using var process = Process.Start(start)!;
        return await ExitCodeOf(process);
    }

    /// <summary>The log while the browser may still be writing it; empty before there is one.</summary>
    private static async Task<string> ReadLog(string log)
    {
        if (!File.Exists(log))
        {
            return string.Empty;
        }

        await using var file = new FileStream(log, FileMode.Open, FileAccess.Read, FileShare.ReadWrite);
        using var reader = new StreamReader(file);
        return await reader.ReadToEndAsync(TestContext.Current.CancellationToken);
    }

    /// <summary>Its exit code once it has ended; it's stopped, browser and all, if it takes a minute.</summary>
    private static async Task<int> ExitCodeOf(Process process)
    {
        using var limit = CancellationTokenSource.CreateLinkedTokenSource(TestContext.Current.CancellationToken);
        limit.CancelAfter(TimeSpan.FromSeconds(60));
        try
        {
            await process.WaitForExitAsync(limit.Token);
            return process.ExitCode;
        }
        finally
        {
            if (!process.HasExited)
            {
                process.Kill(entireProcessTree: true);
            }
        }
    }

    /// <summary>
    /// A made-up site on this computer: a page with a "Run game" button, whose game comes from <c>127.0.0.1</c>, another
    /// origin than the page's <c>localhost</c>. The game is a canvas of 640 by 360 that reports where it's clicked.
    /// </summary>
    private sealed class Pages : IDisposable
    {
        private const string Page = """
            <!DOCTYPE html><title>A made-up game's page</title><body style="margin:0;background:#fff">
            <h1>A made-up game</h1><div style="transform:translateX(40px);overflow:hidden;width:700px;height:400px">
            <button onclick="const f=document.createElement('iframe');f.src='http://127.0.0.1:PORT/game';f.width=640;f.height=360;f.style.border=0;this.replaceWith(f)">Run game</button>
            </div><p>Comments, and more games like this</p>
            """;

        private const string Game = """
            <!DOCTYPE html><body style="margin:0"><canvas width="640" height="360" style="display:block"></canvas><script>
            const c=document.querySelector('canvas');c.getContext('2d').fillRect(0,0,640,360);
            c.onclick=e=>fetch('/clicked?'+Math.round(e.offsetX)+','+Math.round(e.offsetY));</script>
            """;

        private readonly TcpListener _listener = new(IPAddress.Loopback, 0);

        public Pages()
        {
            _listener.Start();
            _ = ServeAsync();
        }

        public int Port => ((IPEndPoint)_listener.LocalEndpoint).Port;

        /// <summary>Where the game was clicked, by its own coordinates.</summary>
        public string? Clicked { get; private set; }

        public void Dispose() => _listener.Dispose();

        /// <summary>
        /// Each connection on its own: a browser opens spare ones it sends nothing on, and one of those mustn't hold up the
        /// page.
        /// </summary>
        private async Task ServeAsync()
        {
            try
            {
                while (true)
                {
                    _ = AnswerAsync(await _listener.AcceptTcpClientAsync());
                }
            }
            catch (Exception e) when (e is ObjectDisposedException or SocketException)
            {
                // The test is over.
            }
        }

        private async Task AnswerAsync(TcpClient client)
        {
            using var closing = client;
            try
            {
                await using var stream = client.GetStream();
                using var reader = new StreamReader(stream, Encoding.ASCII, leaveOpen: true);
                var path = (await reader.ReadLineAsync())?.Split(' ').ElementAtOrDefault(1) ?? string.Empty;
                if (path.StartsWith("/clicked?", StringComparison.Ordinal))
                {
                    Clicked = path["/clicked?".Length..];
                }

                var body = Encoding.UTF8.GetBytes(path switch
                {
                    "/" => Page.Replace("PORT", $"{Port}", StringComparison.Ordinal),
                    "/game" => Game,
                    _ => string.Empty,
                });
                await stream.WriteAsync(Encoding.ASCII.GetBytes($"HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\nContent-Length: {body.Length}\r\nConnection: close\r\n\r\n"));
                await stream.WriteAsync(body);
            }
            catch (IOException)
            {
                // The browser closed the connection first.
            }
        }
    }
}
