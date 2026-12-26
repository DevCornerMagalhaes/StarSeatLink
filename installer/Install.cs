using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using Microsoft.Win32;

internal sealed class Install
{
    const string Key = @"HKEY_CURRENT_USER\Software\Star Seat Link\Setup";
    public readonly string Product = (string)Registry.GetValue(Key, "Product", null);
    public readonly string InstalledVersion = (string)Registry.GetValue(Key, "Version", null);
    public bool Desktop = Registry.GetValue(Key, "Desktop", null) != null;
    public bool Startup = Registry.GetValue(Key, "Startup", null) != null;
    public string Folder = (string)Registry.GetValue(Key, "Directory", null)
        ?? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs", "Star Seat Link");
    public string App { get { return Path.Combine(Folder, "StarSeatLink.exe"); } }
    public bool Installed { get { return Product != null; } }
    public bool Older { get { return Installed && new Version(InstalledVersion) < new Version(Build.Version); } }
    public bool Newer { get { return Installed && new Version(InstalledVersion) > new Version(Build.Version); } }

    public static int Run(string program, string args)
    {
        var start = new ProcessStartInfo(program, args) {
            UseShellExecute = false, CreateNoWindow = true, WorkingDirectory = Environment.SystemDirectory
        };
        using (var process = Process.Start(start))
        {
            process.WaitForExit();
            return process.ExitCode;
        }
    }

    public static Stream Resource(string name)
    {
        return Assembly.GetExecutingAssembly().GetManifestResourceStream(name);
    }

    string Prepare(string msi, Action<string> status)
    {
        if (Newer) throw new InvalidOperationException("Use the newer setup to repair this installation.");
        if (!Installed && File.Exists(App))
            throw new InvalidOperationException("This folder already contains StarSeatLink.exe. Choose another location to keep your portable copy.");
        string path = Path.GetFullPath(Folder).TrimEnd('\\');
        if (path.Length > 220 || path.Contains("\"") || path.StartsWith(@"\\"))
            throw new InvalidOperationException("Select a shorter folder on a local drive.");
        if (!WebRuntime.Present())
        {
            status("Installing Microsoft Edge WebView2");
            WebRuntime.InstallInto(Path.GetDirectoryName(msi));
        }
        status("Preparing Windows Installer");
        using (var source = Resource("payload"))
        using (var target = new FileStream(msi, FileMode.CreateNew))
            source.CopyTo(target);
        string args = "/i \"" + msi + "\" INSTALLDIR=\"" + path + "\" DESKTOPLINK=" + (Desktop ? 1 : 0)
            + " AUTOSTART=" + (Startup ? 1 : 0);
        if (Product == Build.Product) args += " REINSTALL=ALL REINSTALLMODE=vamus";
        status("Installing files and shortcuts");
        return args;
    }

    public void Apply(bool remove, Action<string> status)
    {
        if (Process.GetProcessesByName("StarSeatLink").Length > 0)
            throw new InvalidOperationException("Close Star Seat Link and try again. Setup will leave the running app alone.");
        string temp = Directory.CreateDirectory(Path.Combine(Path.GetTempPath(), "StarSeatLink-" + Guid.NewGuid())).FullName;
        string msi = Path.Combine(temp, "SeatLink.msi");
        try
        {
            if (remove) status("Removing application files");
            string args = remove ? "/x " + Guid.Parse(Product).ToString("B") : Prepare(msi, status);
            int result = Run(Path.Combine(Environment.SystemDirectory, "msiexec.exe"), args + " /qn /norestart");
            if (result == 3010) throw new InvalidOperationException("Windows needs to restart to finish setup. Restart before opening Star Seat Link.");
            if (result != 0) throw new InvalidOperationException("Windows Installer returned " + result + ". Close any other installers and check that you can write to the selected folder.");
            var actual = new Install();
            if (remove ? actual.Installed || File.Exists(App) : actual.Product != Build.Product || !File.Exists(actual.App))
                throw new InvalidOperationException("Windows Installer did not confirm the expected application files.");
        }
        finally
        {
            try {
                File.Delete(msi);
                File.Delete(Path.Combine(temp, WebRuntime.Name));
                Directory.Delete(temp);
            } catch (IOException) { } catch (UnauthorizedAccessException) { }
        }
    }
}
