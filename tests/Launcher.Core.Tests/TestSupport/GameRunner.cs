using Launcher.Core.Launching;
using Launcher.Core.Platform;

namespace Launcher.Core.Tests.TestSupport;

/// <summary>A process runner whose game is <see cref="During"/>, run as it starts; it then reports a normal end after a minute's play.</summary>
internal sealed class GameRunner(Action during) : IProcessRunner
{
    public Action During { get; set; } = during;

    public IRunningProcess Start(LaunchPlan plan)
    {
        During();
        return new Ended();
    }

    private sealed class Ended : IRunningProcess
    {
        public int ProcessId => 0;

        public Task<ProcessOutcome> Completion { get; } = Task.FromResult(new ProcessOutcome(0, TimeSpan.FromMinutes(1), false));

        public void Terminate()
        {
        }

        public void Dispose()
        {
        }
    }
}
