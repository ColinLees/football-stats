using Football.Cli;
using Football.Core;
using Football.Core.Data;
using Football.Core.Validation;

const string Usage = """
    Football stats tools. Run from any folder inside the project.

      football validate [--season YEAR]    check the data (exit code 1 when there are errors)
      football lock YEAR                   lock a season after the data checks pass
      football lock YEAR --unlock          unlock a season, to fix a mistake on purpose
      football add-player "Name"           add a player to data/players.json
      football build-data --out FOLDER     copy the data and write index.json for the web site
      football serve [--port N] [--public] [--no-open] [--rebuild]
                                           run the site on this computer (port 8765). With --public, show the
                                           site as GitHub Pages will show it (port 8766, read only).

    Option for every command: --data FOLDER   use another data folder (default: data in the project)
    """;

try
{
    return Run(args);
}
catch (ToolException e)
{
    Console.Error.WriteLine(e.Message);
    return 1;
}

static int Run(string[] args)
{
    var rest = new List<string>(args);
    string? Take(string name)
    {
        var i = rest.IndexOf(name);
        if (i < 0) return null;
        if (i + 1 >= rest.Count) throw new ToolException($"{name} needs a value.");
        var v = rest[i + 1];
        rest.RemoveRange(i, 2);
        return v;
    }
    bool Flag(string name) => rest.Remove(name);

    var dataOption = Take("--data");
    if (rest.Count == 0 || rest[0] is "-h" or "--help" or "help")
    {
        Console.WriteLine(Usage);
        return rest.Count == 0 ? 1 : 0;
    }
    var command = rest[0];
    rest.RemoveAt(0);

    string DataRoot()
    {
        if (dataOption is not null) return Path.GetFullPath(dataOption);
        var root = ProjectFolder.Find(Directory.GetCurrentDirectory()) ?? ProjectFolder.Find(AppContext.BaseDirectory)
            ?? throw new ToolException("The project folder was not found. Run the command inside the project, or use --data.");
        return Path.Combine(root, "data");
    }

    string Single(string what)
    {
        if (rest.Count != 1) throw new ToolException($"Give one value: {what}.\n\n{Usage}");
        return rest[0];
    }

    switch (command)
    {
        case "validate":
        {
            var season = Take("--season");
            return Validator.ValidateAll(DataRoot(), Console.Out, season);
        }
        case "lock":
        {
            var unlock = Flag("--unlock");
            var season = Single("the season year");
            Console.WriteLine(unlock ? SeasonLock.Unlock(DataRoot(), season) : SeasonLock.Lock(DataRoot(), season));
            return 0;
        }
        case "add-player":
            Console.WriteLine(PlayerList.Add(DataRoot(), Single("the player name")));
            return 0;
        case "build-data":
        {
            var outDir = Take("--out") ?? throw new ToolException("build-data needs --out FOLDER.");
            Console.WriteLine(SiteData.Build(DataRoot(), Path.GetFullPath(outDir)));
            return 0;
        }
        case "serve":
        {
            var pub = Flag("--public");
            var noOpen = Flag("--no-open");
            var rebuild = Flag("--rebuild");
            var portText = Take("--port");
            var site = Take("--site");
            var root = ProjectFolder.Find(Directory.GetCurrentDirectory()) ?? ProjectFolder.Find(AppContext.BaseDirectory)
                ?? throw new ToolException("The project folder was not found. Run the command inside the project.");
            var port = portText is null ? (pub ? 8766 : 8765) : int.Parse(portText);
            using var cts = new CancellationTokenSource();
            Console.CancelKeyPress += (_, e) => { e.Cancel = true; cts.Cancel(); };
            return LocalServer.Run(new LocalServer.Options(root, port, pub, !noOpen, rebuild, site), cts.Token).GetAwaiter().GetResult();
        }
        default:
            throw new ToolException($"Unknown command \"{command}\".\n\n{Usage}");
    }
}
