namespace Football.Web.Shared;

/// <summary>Which column a table is sorted by, and in which direction.</summary>
public sealed class TableState
{
    public string Key { get; private set; } = "g";
    public bool Asc { get; private set; }

    public void Click(string key)
    {
        if (Key == key) Asc = !Asc;
        else { Key = key; Asc = key == "n"; }
    }
}
