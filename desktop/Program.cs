using System.Diagnostics;
using System.Text;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

namespace DealHunter;

internal sealed class Workspace : Form
{
    const string Home = "http://127.0.0.1:3000/?desktop=1#willhaben";
    readonly SplitContainer split = new() { Dock = DockStyle.Fill, SplitterWidth = 5 };
    readonly WebView2 workspace = new() { Dock = DockStyle.Fill };
    readonly WebView2 market = new() { Dock = DockStyle.Fill };
    readonly ToolStripLabel status = new("willhaben.at");
    readonly ToolStripButton back = new("←"), forward = new("→"), expand = new("Развернуть");
    readonly bool smoke;
    bool ready;
    string? next;
    string? last;
    internal int Result { get; private set; }

    internal Workspace(bool test)
    {
        smoke = test;
        Text = "DealHunter AI";
        StartPosition = FormStartPosition.CenterScreen;
        MinimumSize = new Size(840, 560);
        ClientSize = new Size(1370, 860);
        if (smoke)
        {
            Result = 1;
            ShowInTaskbar = false;
            Opacity = 0;
            var timeout = new System.Windows.Forms.Timer { Interval = 20000 };
            timeout.Tick += (_, _) => { timeout.Stop(); Close(); };
            timeout.Start();
        }
        else WindowState = FormWindowState.Maximized;

        var bar = new ToolStrip
        {
            GripStyle = ToolStripGripStyle.Hidden,
            BackColor = Color.White,
            ForeColor = Color.FromArgb(21, 47, 62),
            Font = new Font("Segoe UI", 10),
            Padding = new Padding(6, 6, 6, 6),
            Renderer = new ToolStripSystemRenderer()
        };
        back.ToolTipText = "Назад";
        forward.ToolTipText = "Вперёд";
        back.Click += (_, _) => { if (market.CanGoBack) market.GoBack(); };
        forward.Click += (_, _) => { if (market.CanGoForward) market.GoForward(); };
        var reload = new ToolStripButton("Обновить");
        reload.Click += (_, _) => { if (!smoke) market.Reload(); };
        var results = new ToolStripButton("К выдаче");
        results.Click += (_, _) => { if (last != null && !smoke) market.CoreWebView2.Navigate(last); };
        expand.Alignment = ToolStripItemAlignment.Right;
        expand.Click += (_, _) => FocusResults(!split.Panel1Collapsed);
        var close = new ToolStripButton("Закрыть") { Alignment = ToolStripItemAlignment.Right };
        close.Click += (_, _) => HideResults();
        status.ForeColor = Color.FromArgb(3, 117, 82);
        bar.Items.AddRange(new ToolStripItem[] { back, forward, reload, results, new ToolStripSeparator(),
            status, close, expand });
        Controls.Add(split);
        split.Panel1.Controls.Add(workspace);
        split.Panel2.Controls.Add(market);
        split.Panel2.Controls.Add(bar);
        split.Panel1MinSize = 340;
        split.Panel2MinSize = 360;
        split.BackColor = Color.FromArgb(221, 228, 235);
        split.Panel2Collapsed = true;
        Shown += Start;
    }

    void FocusResults(bool full)
    {
        split.Panel1Collapsed = full;
        expand.Text = full ? "К поиску" : "Развернуть";
    }

    void HideResults()
    {
        FocusResults(false);
        split.Panel2Collapsed = true;
        Text = "DealHunter AI";
    }

    static async Task<CoreWebView2> Initialize(WebView2 view, string name)
    {
        var path = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "DealHunterAI", "Browser", name);
        var environment = await CoreWebView2Environment.CreateAsync(userDataFolder: path);
        await view.EnsureCoreWebView2Async(environment);
        var core = view.CoreWebView2;
        core.Settings.AreHostObjectsAllowed = false;
        core.Settings.IsPasswordAutosaveEnabled = false;
        core.Settings.IsGeneralAutofillEnabled = false;
        core.PermissionRequested += (_, e) => e.State = CoreWebView2PermissionState.Deny;
        core.DownloadStarting += (_, e) => e.Cancel = true;
        return core;
    }

    static bool IsLocal(string address) =>
        Uri.TryCreate(address, UriKind.Absolute, out var uri) && uri.Scheme == "http" &&
        uri.Host == "127.0.0.1" && uri.Port == 3000 && uri.AbsolutePath == "/" && uri.UserInfo == "";

    async void Start(object? sender, EventArgs args)
    {
        try
        {
            if (smoke) Result = 10;
            var local = await Initialize(workspace, smoke ? "TestWorkspace" : "Workspace");
            if (smoke) Result = 11;
            market.CreateControl();
            var remote = await Initialize(market, smoke ? "TestMarket" : "Marketplace");
            if (smoke) Result = 12;
            if (IsDisposed) return;
            remote.Settings.IsWebMessageEnabled = false;
            remote.NavigationStarting += (_, e) =>
            {
                if (!smoke && !MarketSearch.IsMarketplace(e.Uri))
                {
                    e.Cancel = true;
                    status.Text = "Внешняя ссылка заблокирована";
                    return;
                }
                status.Text = "Загружаем willhaben.at…";
                Text = "DealHunter AI · Загрузка Willhaben";
            };
            remote.NewWindowRequested += (_, e) =>
            {
                e.Handled = true;
                if (e.IsUserInitiated && MarketSearch.IsMarketplace(e.Uri) && !smoke)
                    remote.Navigate(e.Uri);
            };
            remote.HistoryChanged += (_, _) =>
            {
                back.Enabled = remote.CanGoBack;
                forward.Enabled = remote.CanGoForward;
            };
            remote.NavigationCompleted += (_, e) =>
            {
                if (e.WebErrorStatus == CoreWebView2WebErrorStatus.OperationCanceled) return;
                var ok = e.IsSuccess && e.HttpStatusCode < 400;
                status.Text = ok ? "willhaben.at" : "Не удалось загрузить. Нажмите «Обновить»";
                Text = split.Panel2Collapsed ? "DealHunter AI" :
                    ok ? "DealHunter AI · Willhaben" : "DealHunter AI · Ошибка загрузки";
                if (smoke)
                {
                    Result = ok && !split.Panel2Collapsed && !remote.Settings.IsWebMessageEnabled &&
                        last == Smoke.Expected ? 0 : 19;
                    BeginInvoke(Close);
                }
            };
            local.NavigationStarting += (_, e) =>
            {
                if (smoke) Result = 13;
                if (!smoke && !IsLocal(e.Uri)) { e.Cancel = true; return; }
                ready = false;
            };
            local.NewWindowRequested += (_, e) =>
            {
                e.Handled = true;
                if (!smoke && e.IsUserInitiated && Uri.TryCreate(e.Uri, UriKind.Absolute, out var uri) &&
                    uri.Scheme == "https" && uri.IsDefaultPort && uri.UserInfo == "" &&
                    uri.IdnHost is "www.willhaben.at" or "hilfe.willhaben.at" or "myaccount.google.com")
                {
                    try { Process.Start(new ProcessStartInfo(uri.AbsoluteUri) { UseShellExecute = true }); }
                    catch (System.ComponentModel.Win32Exception) { }
                }
            };
            local.WebMessageReceived += (_, e) =>
            {
                if (smoke) Result = 14;
                if (!smoke && !IsLocal(e.Source)) return;
                if (e.WebMessageAsJson == "\"hide\"")
                {
                    HideResults();
                    return;
                }
                if (e.WebMessageAsJson == "\"ready\"")
                {
                    ready = true;
                    if (smoke) Result = 15;
                    Deliver();
                    return;
                }
                var address = MarketSearch.Address(e.WebMessageAsJson);
                if (address == null) return;
                if (smoke) Result = 16;
                last = address;
                FocusResults(false);
                if (split.Panel2Collapsed)
                {
                    split.Panel2Collapsed = false;
                    split.SplitterDistance = Math.Clamp(split.Width / 3, 370, 510);
                }
                if (smoke) remote.NavigateToString("<h1>DEMO · Kleiderständer</h1>");
                else remote.Navigate(address);
            };
            if (smoke) { next = Smoke.Payload; local.NavigateToString(Smoke.Html); }
            else
            {
                local.Navigate(Home);
                _ = Task.Run(ReadCommands);
            }
        }
        catch (Exception)
        {
            Result = 1;
            if (!smoke && !IsDisposed)
                MessageBox.Show("Не удалось запустить просмотр. Проверьте Microsoft Edge WebView2 и перезапустите DealHunter.", "DealHunter AI");
            Close();
        }
    }

    void ReadCommands()
    {
        try
        {
            using var input = new StreamReader(Console.OpenStandardInput(), Encoding.UTF8);
            while (input.ReadLine() is { } line)
            {
                if (line.Length > 32768) continue;
                BeginInvoke(() =>
                {
                    if (WindowState == FormWindowState.Minimized) WindowState = FormWindowState.Normal;
                    Activate();
                    if (line == "{}") return;
                    next = line;
                    var source = workspace.CoreWebView2.Source;
                    if (ready && source == Home) Deliver();
                    else if (IsLocal(source) && source != Home)
                    {
                        ready = false;
                        workspace.CoreWebView2.Navigate(Home);
                    }
                });
            }
            BeginInvoke(Close);
        }
        catch (Exception ex) when (ex is IOException or InvalidOperationException) { }
    }

    void Deliver()
    {
        if (next == null || !ready || (!smoke && !IsLocal(workspace.CoreWebView2.Source))) return;
        workspace.CoreWebView2.PostWebMessageAsJson(next);
        next = null;
    }
}

internal static class Program
{
    [STAThread]
    static int Main(string[] args)
    {
        ApplicationConfiguration.Initialize();
        var smoke = args.SequenceEqual(new[] { "--smoke" });
        if (smoke && !Smoke.Validate()) return 2;
        using var form = new Workspace(smoke);
        Application.Run(form);
        return form.Result;
    }
}
