namespace Football.Core;

/// <summary>A stop with a message for the user. The command line prints the message and returns exit code 1.</summary>
public sealed class ToolException(string message) : Exception(message);
