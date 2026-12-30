namespace Football.Core.Data;

public static class ProjectFolder
{
    /// <summary>The project folder: the first folder, from the start folder upward, that has FootballStats.sln.</summary>
    public static string? Find(string start)
    {
        var dir = new DirectoryInfo(start);
        while (dir is not null && !File.Exists(Path.Combine(dir.FullName, "FootballStats.sln"))) dir = dir.Parent;
        return dir?.FullName;
    }
}
