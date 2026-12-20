using System.Diagnostics;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace OblivionAtlas.Desktop;

internal sealed class BackendHost : IDisposable
{
    private readonly string appDirectory;
    private readonly string dataDirectory;
    private readonly string version;
    private readonly StringBuilder output = new();
    private readonly object outputLock = new();
    private FileStream? instanceLock;
    private Process? process;
    private int port;

    internal BackendHost(string[] args)
    {
        var installDirectory = AppContext.BaseDirectory;
        appDirectory = Path.Combine(installDirectory, "App");
        var python = Path.Combine(appDirectory, "runtime", "python.exe");
        var versionFile = Path.Combine(appDirectory, "VERSION");
        if (!File.Exists(python) || !File.Exists(versionFile))
            throw new FileNotFoundException("Application files are incomplete. Reinstall Oblivion Atlas without deleting your data.");
        version = File.ReadAllText(versionFile).Trim();

        var local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
        dataDirectory = Path.Combine(local, "OblivionAtlas");
        if (args.Length == 2 && args[0] == "--test-data")
            dataDirectory = Path.GetFullPath(args[1]);
        else if (args.Length != 0)
            throw new ArgumentException("Unrecognized desktop launch option.");

        Directory.CreateDirectory(Path.Combine(dataDirectory, "run"));
        try
        {
            instanceLock = new FileStream(
                Path.Combine(dataDirectory, "run", "desktop.lock"),
                FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None, 1,
                FileOptions.DeleteOnClose);
        }
        catch (IOException)
        {
            throw new InvalidOperationException("Oblivion Atlas is already open for this Windows account.");
        }
    }

    internal string Version => version;
    internal string DataDirectory => dataDirectory;
    internal string Url => $"http://127.0.0.1:{port}/";
    internal bool HasExited => process is { HasExited: true };
    internal string LastOutput => RecentOutput();

    internal async Task StartAsync(CancellationToken cancellation)
    {
        var python = Path.Combine(appDirectory, "runtime", "python.exe");
        foreach (var candidate in new[] { 8765, 8775, 8785, 8795, 8805 })
        {
            cancellation.ThrowIfCancellationRequested();
            if (!PortAvailable(candidate)) continue;
            port = candidate;
            var info = new ProcessStartInfo(python)
            {
                WorkingDirectory = appDirectory,
                Arguments = $"-I -B -m atlas.serve --port {port}",
                UseShellExecute = false,
                CreateNoWindow = true,
                RedirectStandardOutput = true,
                RedirectStandardError = true,
            };
            info.Environment["ATLAS_DATA"] = dataDirectory;
            info.Environment["PYTHONUTF8"] = "1";
            process = new Process { StartInfo = info, EnableRaisingEvents = true };
            process.OutputDataReceived += (_, e) => AppendOutput(e.Data);
            process.ErrorDataReceived += (_, e) => AppendOutput(e.Data);
            if (!process.Start()) throw new InvalidOperationException("The backend process could not start.");
            process.BeginOutputReadLine();
            process.BeginErrorReadLine();
            if (await WaitForHealthAsync(cancellation)) return;
            var message = RecentOutput();
            Stop();
            if (message.Contains($"Port {port} is occupied", StringComparison.OrdinalIgnoreCase))
                continue;
            throw new InvalidOperationException("The local service did not start. " + message);
        }
        throw new InvalidOperationException("No available local port was found. Close another Atlas instance and try again.");
    }

    private async Task<bool> WaitForHealthAsync(CancellationToken cancellation)
    {
        using var client = new HttpClient(new HttpClientHandler { UseProxy = false })
        {
            Timeout = TimeSpan.FromSeconds(1)
        };
        for (var attempt = 0; attempt < 100; attempt++)
        {
            cancellation.ThrowIfCancellationRequested();
            if (process?.HasExited == true) return false;
            try
            {
                using var response = await client.GetAsync(Url + "api/v1/health", cancellation);
                if (response.IsSuccessStatusCode && OwnsMarker())
                {
                    using var json = JsonDocument.Parse(await response.Content.ReadAsStringAsync(cancellation));
                    var root = json.RootElement;
                    if (root.GetProperty("service").GetString() == "Oblivion Atlas" &&
                        root.GetProperty("version").GetString() == version &&
                        root.GetProperty("ok").GetBoolean()) return true;
                }
            }
            catch (HttpRequestException) { }
            catch (TaskCanceledException) when (!cancellation.IsCancellationRequested) { }
            catch (IOException) { }
            catch (JsonException) { }
            await Task.Delay(150, cancellation);
        }
        return false;
    }

    private bool OwnsMarker()
    {
        if (process is null) return false;
        var marker = Path.Combine(dataDirectory, "run", $"server-{port}.json");
        if (!File.Exists(marker)) return false;
        using var json = JsonDocument.Parse(File.ReadAllText(marker));
        return json.RootElement.GetProperty("pid").GetInt32() == process.Id;
    }

    private static bool PortAvailable(int value)
    {
        try
        {
            using var socket = new Socket(AddressFamily.InterNetwork, SocketType.Stream, ProtocolType.Tcp);
            socket.Bind(new IPEndPoint(IPAddress.Loopback, value));
            return true;
        }
        catch (SocketException) { return false; }
    }

    private void AppendOutput(string? line)
    {
        if (line is null) return;
        lock (outputLock)
        {
            output.AppendLine(line);
            if (output.Length > 8000) output.Remove(0, output.Length - 8000);
        }
    }

    private string RecentOutput()
    {
        lock (outputLock)
            return output.Length == 0 ? "Check the application files and available disk space." : output.ToString().Trim();
    }

    internal void Stop()
    {
        if (process is null) return;
        try
        {
            if (!process.HasExited && OwnsMarker())
            {
                var marker = Path.Combine(dataDirectory, "run", $"server-{port}.json");
                using var json = JsonDocument.Parse(File.ReadAllText(marker));
                var token = json.RootElement.GetProperty("instance").GetString();
                if (token is not null && Regex.IsMatch(token, "^[a-f0-9]{32}$"))
                    File.WriteAllText(Path.Combine(dataDirectory, "run", token + ".stop"), "");
            }
            if (!process.HasExited && !process.WaitForExit(15000))
                process.Kill(entireProcessTree: true);
        }
        catch (InvalidOperationException) { }
        catch (IOException) { }
        finally
        {
            process.Dispose();
            process = null;
        }
    }

    public void Dispose()
    {
        Stop();
        instanceLock?.Dispose();
        instanceLock = null;
    }
}
