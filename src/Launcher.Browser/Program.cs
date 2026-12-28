using Launcher.Browser;

Log.Open(Options.LogFileOf(args));
if (!Options.TryParse(args, out var options, out var error))
{
    Log.Write("Arguments: " + error);
    return ExitCode.BadArguments;
}

if (!OperatingSystem.IsWindows())
{
    Log.Write("WebView2 is Windows' alone.");
    return ExitCode.NoWebView2;
}

// WebView2 wants a single-threaded apartment, which top-level statements can't ask for with an attribute.
var exitCode = ExitCode.Failed;
var ui = new Thread(() => exitCode = Session.Run(options));
ui.SetApartmentState(ApartmentState.STA);
ui.Start();
ui.Join();
return exitCode;
