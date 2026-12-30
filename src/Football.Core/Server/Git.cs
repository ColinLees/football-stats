using System.Diagnostics;

namespace Football.Core.Server;

public sealed record GitResult(int ExitCode, string Output, string Error)
{
    public bool Ok => ExitCode == 0;
}

/// <summary>Runs git commands in the project folder. A test can replace it.</summary>
public interface IGit
{
    GitResult Run(params string[] args);
}

public sealed class ProcessGit(string root) : IGit
{
    public GitResult Run(params string[] args)
    {
        var info = new ProcessStartInfo("git")
        {
            RedirectStandardOutput = true, RedirectStandardError = true, UseShellExecute = false, CreateNoWindow = true,
            StandardOutputEncoding = System.Text.Encoding.UTF8, StandardErrorEncoding = System.Text.Encoding.UTF8,
        };
        info.ArgumentList.Add("-C");
        info.ArgumentList.Add(root);
        foreach (var a in args) info.ArgumentList.Add(a);
        using var p = Process.Start(info)!;
        var err = p.StandardError.ReadToEndAsync();
        var output = p.StandardOutput.ReadToEnd();
        p.WaitForExit();
        return new GitResult(p.ExitCode, output, err.Result);
    }
}
