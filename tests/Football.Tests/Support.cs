using System.Text.Json.Nodes;

namespace Football.Tests;

public static class Support
{
    /// <summary>The project folder: the first folder above the test files that has FootballStats.sln.</summary>
    public static string ProjectRoot { get; } = FindRoot();

    public static string DataRoot => Path.Combine(ProjectRoot, "data");

    static string FindRoot()
    {
        var dir = new DirectoryInfo(AppContext.BaseDirectory);
        while (dir is not null && !File.Exists(Path.Combine(dir.FullName, "FootballStats.sln"))) dir = dir.Parent;
        return dir?.FullName ?? throw new InvalidOperationException("FootballStats.sln not found above " + AppContext.BaseDirectory);
    }

    /// <summary>A reference file made once from the earlier JavaScript and Python code.</summary>
    public static JsonNode Reference(string name) =>
        JsonNode.Parse(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "reference", name)))!;
}
