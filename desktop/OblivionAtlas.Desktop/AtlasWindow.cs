using System.Diagnostics;
using System.Text.Json;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

namespace OblivionAtlas.Desktop;

internal sealed class AtlasWindow : Form
{
    private readonly BackendHost backend;
    private readonly CancellationTokenSource closing = new();
    private readonly WebView2 browser = new() { Dock = DockStyle.Fill, Visible = false };
    private readonly Panel loading = new() { Dock = DockStyle.Fill };
    private readonly Label status = new()
    {
        AutoSize = true,
        Font = new Font("Segoe UI", 14),
        ForeColor = Color.FromArgb(218, 197, 151),
        Text = "Starting Oblivion Atlas…"
    };
    private readonly MenuStrip menu = new();
    private readonly System.Windows.Forms.Timer monitor = new() { Interval = 2000 };
    private bool fullScreen;
    private FormBorderStyle previousBorder;
    private FormWindowState previousState;

    internal AtlasWindow(string[] args)
    {
        backend = new BackendHost(args);
        Text = $"Oblivion Atlas {backend.Version}";
        StartPosition = FormStartPosition.CenterScreen;
        ClientSize = new Size(1280, 800);
        MinimumSize = new Size(780, 540);
        BackColor = Color.FromArgb(25, 31, 37);
        KeyPreview = true;
        Icon = Icon.ExtractAssociatedIcon(Environment.ProcessPath!);

        var file = new ToolStripMenuItem("File");
        file.DropDownItems.Add("Open in browser", null, (_, _) => OpenExternal(backend.Url));
        file.DropDownItems.Add("Check for updates", null, async (_, _) => await CheckForUpdatesAsync());
        file.DropDownItems.Add(new ToolStripSeparator());
        file.DropDownItems.Add("Exit", null, (_, _) => Close());
        var view = new ToolStripMenuItem("View");
        var fullscreen = new ToolStripMenuItem("Fullscreen", null, (_, _) => ToggleFullScreen())
        {
            ShortcutKeys = Keys.F11
        };
        view.DropDownItems.Add(fullscreen);
        menu.Items.Add(file);
        menu.Items.Add(view);
        menu.Dock = DockStyle.Top;
        MainMenuStrip = menu;

        loading.BackColor = BackColor;
        var center = new TableLayoutPanel
        {
            Dock = DockStyle.Fill,
            ColumnCount = 1,
            RowCount = 2,
            BackColor = BackColor,
        };
        center.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100));
        center.RowStyles.Add(new RowStyle(SizeType.Percent, 50));
        center.RowStyles.Add(new RowStyle(SizeType.Percent, 50));
        var upper = new FlowLayoutPanel { Dock = DockStyle.Fill, FlowDirection = FlowDirection.TopDown };
        upper.Controls.Add(status);
        upper.Controls.Add(new ProgressBar { Style = ProgressBarStyle.Marquee, Width = 280, MarqueeAnimationSpeed = 25 });
        center.Controls.Add(upper, 0, 1);
        loading.Controls.Add(center);
        Controls.Add(browser);
        Controls.Add(loading);
        Controls.Add(menu);

        browser.NavigationCompleted += (_, e) =>
        {
            if (e.IsSuccess)
            {
                loading.Visible = false;
                browser.Visible = true;
            }
            else
                ShowStartupError("The application page could not load. Check the installed frontend files.");
        };
        monitor.Tick += (_, _) =>
        {
            if (backend.HasExited)
                ShowStartupError("The local service stopped unexpectedly. " + backend.LastOutput);
        };
    }

    protected override async void OnShown(EventArgs e)
    {
        base.OnShown(e);
        try
        {
            await backend.StartAsync(closing.Token);
            status.Text = "Opening your journal…";
            _ = CoreWebView2Environment.GetAvailableBrowserVersionString();
            var profile = Path.Combine(backend.DataDirectory, "cache", "webview2");
            Directory.CreateDirectory(profile);
            var environment = await CoreWebView2Environment.CreateAsync(userDataFolder: profile);
            await browser.EnsureCoreWebView2Async(environment);
            browser.CoreWebView2.Settings.AreDevToolsEnabled = false;
            browser.CoreWebView2.Settings.IsStatusBarEnabled = false;
            browser.CoreWebView2.NavigationStarting += (_, nav) =>
            {
                if (!IsLocal(nav.Uri))
                {
                    nav.Cancel = true;
                    OpenExternal(nav.Uri);
                }
            };
            browser.CoreWebView2.NewWindowRequested += (_, request) =>
            {
                request.Handled = true;
                OpenExternal(request.Uri);
            };
            browser.KeyDown += (_, key) =>
            {
                if (key.KeyCode == Keys.F11) ToggleFullScreen();
            };
            browser.Source = new Uri(backend.Url);
            monitor.Start();
        }
        catch (OperationCanceledException) when (closing.IsCancellationRequested) { }
        catch (Exception error)
        {
            ShowStartupError(error.Message + "\n\nIf WebView2 is missing, install the Microsoft Edge WebView2 Runtime, then reopen Atlas.");
        }
    }

    private bool IsLocal(string address)
    {
        return Uri.TryCreate(address, UriKind.Absolute, out var target)
            && target.Scheme == Uri.UriSchemeHttp
            && target.Host == "127.0.0.1"
            && target.Port == new Uri(backend.Url).Port;
    }

    private static void OpenExternal(string address)
    {
        if (!Uri.TryCreate(address, UriKind.Absolute, out var uri) ||
            (uri.Scheme != Uri.UriSchemeHttp && uri.Scheme != Uri.UriSchemeHttps)) return;
        Process.Start(new ProcessStartInfo(uri.AbsoluteUri) { UseShellExecute = true });
    }

    private void ShowStartupError(string message)
    {
        monitor.Stop();
        status.Text = "Atlas could not start";
        MessageBox.Show(this, message, "Oblivion Atlas", MessageBoxButtons.OK, MessageBoxIcon.Error);
        Close();
    }

    private void ToggleFullScreen()
    {
        if (!fullScreen)
        {
            previousBorder = FormBorderStyle;
            previousState = WindowState;
            FormBorderStyle = FormBorderStyle.None;
            WindowState = FormWindowState.Maximized;
            menu.Visible = false;
        }
        else
        {
            menu.Visible = true;
            FormBorderStyle = previousBorder;
            WindowState = previousState;
        }
        fullScreen = !fullScreen;
    }

    private async Task CheckForUpdatesAsync()
    {
        try
        {
            using var client = new HttpClient { Timeout = TimeSpan.FromSeconds(10) };
            client.DefaultRequestHeaders.UserAgent.ParseAdd("OblivionAtlas/" + backend.Version);
            using var response = await client.GetAsync("https://api.github.com/repos/SmashAtoms/Oblivion-Tracker/releases/latest", closing.Token);
            response.EnsureSuccessStatusCode();
            using var json = JsonDocument.Parse(await response.Content.ReadAsStringAsync(closing.Token));
            var tag = json.RootElement.GetProperty("tag_name").GetString()?.TrimStart('v');
            if (!TryParseReleaseVersion(tag, out var latest) || !TryParseReleaseVersion(backend.Version, out var current))
                throw new InvalidOperationException("The release version could not be read.");
            if (latest <= current)
            {
                MessageBox.Show(this, "You have the newest published version.", "Oblivion Atlas", MessageBoxButtons.OK, MessageBoxIcon.Information);
                return;
            }
            if (MessageBox.Show(this, $"Version {latest} is available. Open the release page to download the installer?",
                    "Oblivion Atlas update", MessageBoxButtons.YesNo, MessageBoxIcon.Information) == DialogResult.Yes)
                OpenExternal("https://github.com/SmashAtoms/Oblivion-Tracker/releases/latest");
        }
        catch (OperationCanceledException) when (closing.IsCancellationRequested) { }
        catch (Exception error)
        {
            MessageBox.Show(this, "Could not check for updates. Atlas works offline. " + error.Message,
                "Oblivion Atlas", MessageBoxButtons.OK, MessageBoxIcon.Information);
        }
    }

    private static bool TryParseReleaseVersion(string? value, out Version version)
    {
        version = new Version();
        if (string.IsNullOrWhiteSpace(value))
            return false;
        var numeric = value.Split('-', 2)[0];
        if (Version.TryParse(numeric, out var parsed))
        {
            version = parsed;
            return true;
        }
        return false;
    }

    protected override void OnFormClosing(FormClosingEventArgs e)
    {
        monitor.Stop();
        closing.Cancel();
        browser.Dispose();
        backend.Dispose();
        base.OnFormClosing(e);
    }
}
