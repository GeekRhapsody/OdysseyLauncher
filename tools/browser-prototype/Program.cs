using Launcher.Browser;

// 0: the player quit. 1: it failed. 2: bad arguments. The reason is in the log.
if (!Options.TryParse(args, out var options, out var error))
{
    Log.Open(Options.DefaultLogFile);
    Log.Write("Arguments: " + error);
    return 2;
}

Log.Open(options.LogFile);

// WebView2 wants a single-threaded apartment, which top-level statements can't ask for with an attribute.
var exitCode = 1;
var ui = new Thread(() => exitCode = Session.Run(options));
ui.SetApartmentState(ApartmentState.STA);
ui.Start();
ui.Join();
return exitCode;
