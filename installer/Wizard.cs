using System;
using System.Diagnostics;
using System.IO;
using System.Threading;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Markup;
using System.Windows.Media;
using System.Windows.Media.Animation;
using System.Windows.Media.Imaging;

internal sealed class Wizard
{
    readonly Install model = new Install();
    readonly Window window;
    bool busy;
    Action next, other;
    T Get<T>(string name) where T : FrameworkElement { return (T)window.FindName(name); }
    void Show(string name, bool visible) { Get<FrameworkElement>(name).Visibility = visible ? Visibility.Visible : Visibility.Collapsed; }
    void Text(string name, string value) { Get<TextBlock>(name).Text = value; }
    void Close() { window.Close(); }

    [STAThread]
    static void Main()
    {
        bool first;
        using (var mutex = new Mutex(true, @"Local\StarSeatLinkSetup", out first))
        {
            if (!first) { MessageBox.Show("Setup is already open.", "Star Seat Link"); return; }
            try { new Application().Run(new Wizard().window); }
            catch (Exception e) { MessageBox.Show(e.Message, "Star Seat Link Setup"); }
        }
    }

    public Wizard()
    {
        using (var ui = Install.Resource("ui")) window = (Window)XamlReader.Load(ui);
        window.Icon = BitmapFrame.Create(Install.Resource("icon"));
        Get<Image>("Sticks").Source = BitmapFrame.Create(Install.Resource("art"));
        Get<Grid>("TitleBar").MouseLeftButtonDown += (s,e) => { if (!e.Handled) window.DragMove(); };
        Get<Button>("Exit").Click += (s,e) => Close();
        Get<Button>("Finish").Click += (s,e) => Close();
        Get<Button>("Next").Click += (s,e) => Invoke(next);
        Get<Button>("Other").Click += (s,e) => Invoke(other);
        Get<Button>("Browse").Click += (s,e) => Invoke(Browse);
        window.Closing += (s,e) => e.Cancel = busy;
        window.KeyDown += (s,e) => { if (e.Key == System.Windows.Input.Key.Escape && !busy) Close(); };
        Get<CheckBox>("Desktop").IsChecked = model.Desktop;
        Get<CheckBox>("Startup").IsChecked = model.Startup;
        Welcome();
    }

    void Invoke(Action action)
    {
        try { if (!busy && action != null) action(); }
        catch (Exception e) { Error(e); }
    }

    void Page(string step, string title, string description, string note,
        string primary, Action go, string secondary, Action back)
    {
        Text("Step", step);
        Text("Heading", title);
        Text("Description", description);
        Text("Note", note);
        Show("Details", note != null);
        Show("Options", false);
        Show("Finish", false);
        Show("Next", go != null);
        Show("Other", back != null);
        Show("Progress", busy);
        Get<ProgressBar>("Progress").IsIndeterminate = busy;
        Get<Button>("Exit").IsEnabled = !busy;
        Get<Button>("Next").Content = primary;
        Get<Button>("Next").IsDefault = primary != "Launch app" && primary != "Uninstall";
        Get<Button>("Other").Content = secondary;
        next = go;
        other = back;
        if (SystemParameters.ClientAreaAnimation)
            Get<StackPanel>("Page").BeginAnimation(UIElement.OpacityProperty,
                new DoubleAnimation(0.25, 1, TimeSpan.FromMilliseconds(180)));
    }

    void Welcome()
    {
        string label = "WINDOWS  /  X64      " + Build.Label;
        if (model.Installed)
        {
            Page(label, "Manage Star Seat Link", "Your saved mappings and LED settings stay in place.",
                model.Newer ? "A newer version is installed. Use its setup file for repairs." : model.Folder,
                model.Newer ? "Close" : model.Older ? "Update" : "Repair",
                model.Newer ? (Action)Close : Check, "Uninstall", Confirm);
            return;
        }
        Page(label, "Welcome, pilot", "Connect Star Citizen telemetry to your VKB controls. Set up automatic mode changes and keep your game bindings.",
            "Setup runs for your Windows account. You can leave your sticks unplugged. Setup never accesses USB devices.",
            "Get started  →", Check, "Cancel", Close);
    }

    void Check()
    {
        bool found = WebRuntime.Present();
        Page("01  /  SYSTEM CHECK", "System check", "Windows x64 is ready. Python is included in the app.",
            found ? "Microsoft Edge WebView2 Runtime is installed.\nNo additional download is needed."
                  : "WebView2 is missing. Setup will download and install the Microsoft runtime when you continue with installation. Internet access is required.",
            model.Installed ? (model.Older ? "Update" : "Repair") : "Continue  →",
            model.Installed ? (Action)Apply : Preferences, "Back", Welcome);
    }

    void Browse()
    {
        using (var picker = new System.Windows.Forms.FolderBrowserDialog())
        {
            picker.Description = "Select a parent folder for Star Seat Link.";
            if (picker.ShowDialog() != System.Windows.Forms.DialogResult.OK) return;
            model.Folder = Path.Combine(picker.SelectedPath, "Star Seat Link");
            Folder();
        }
    }

    void Folder()
    {
        Text("Folder", model.Folder);
        Get<TextBlock>("Folder").ToolTip = model.Folder;
    }

    void Preferences()
    {
        Page("02  /  PREFERENCES", "Installation options", "A Start menu shortcut is included.",
            "Starting the live app clears temporary VKB modifiers. Automatic launch is optional.",
            "Install", Apply, "Back", Check);
        Show("Options", true);
        Folder();
    }

    void Confirm()
    {
        Page("MAINTENANCE", "Remove Star Seat Link?", "This removes the installed application and its shortcuts.",
            "Your saved settings and the shared WebView2 Runtime will stay on this PC.",
            "Uninstall", () => Work(true), "Back", Welcome);
    }

    void Apply()
    {
        model.Desktop = Get<CheckBox>("Desktop").IsChecked == true;
        model.Startup = Get<CheckBox>("Startup").IsChecked == true;
        Work(false);
    }

    async void Work(bool remove)
    {
        busy = true;
        try
        {
            Page("03  /  PROGRESS", remove ? "Uninstalling" : model.Installed && !model.Older ? "Repairing" : "Installing",
                "Preparing setup", null, null, null, null, null);
            await Task.Run(() => model.Apply(remove, s => window.Dispatcher.Invoke(() => Text("Description", s))));
            busy = false;
            Done(remove);
        }
        catch (Exception e) { busy = false; Error(e); }
    }

    void Done(bool remove)
    {
        if (remove)
            Page("COMPLETE", "Application removed", "Your saved settings are still available for a future installation.",
                 null, "Finish", Close, null, null);
        else
            Page("04  /  COMPLETE", "Ready for flight", "Star Seat Link is installed. You can close setup and open the app later from the Start menu.",
                "Launching the live app clears temporary VKB modifiers. Release all controls first.",
                "Launch app", () => {
                    Process.Start(new ProcessStartInfo(model.App) { WorkingDirectory = model.Folder, UseShellExecute = false });
                    Close();
                }, "VKB guide ↗", () => Process.Start("https://github.com/DevCornerMagalhaes/StarSeatLink#configure-each-stick-in-vkbdevcfg"));
        Show("Finish", !remove);
    }

    void Error(Exception e)
    {
        Page("SETUP", "Setup needs attention", e.Message, null, "Close", Close, "Start over", Welcome);
    }
}
