using System;
using System.IO;
using System.Net;
using System.Runtime.InteropServices;
using System.Security.Cryptography.X509Certificates;
using Microsoft.Win32;

internal static class WebRuntime
{
    public const string Name = "MicrosoftEdgeWebview2Setup.exe";
    const string Edge = @"\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}";

    public static bool Present()
    {
        foreach (var root in new[] { @"HKEY_LOCAL_MACHINE\SOFTWARE\WOW6432Node", @"HKEY_CURRENT_USER\Software" })
        {
            Version version;
            if (Version.TryParse(Registry.GetValue(root + Edge, "pv", null) as string, out version)
                && version.Major > 0) return true;
        }
        return false;
    }

    [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)]
    struct FileInfoNative
    {
        public int Size;
        public string Path;
        public IntPtr Handle, Subject;
    }

    [StructLayout(LayoutKind.Sequential)]
    struct TrustData
    {
        public int Size;
        public IntPtr Callbacks, Client;
        public int UI, Revocation, Choice;
        public IntPtr File;
        public int Action;
        public IntPtr State, URL;
        public int Flags, Context;
        public IntPtr Signature;
    }

    [DllImport("wintrust.dll", ExactSpelling=true)]
    static extern int WinVerifyTrust(IntPtr parent, ref Guid action, ref TrustData data);

    internal static bool Trusted(string path)
    {
        var action = new Guid("00AAC56B-CD44-11D0-8CC2-00C04FC295EE");
        var file = new FileInfoNative { Size = Marshal.SizeOf(typeof(FileInfoNative)), Path = path };
        var data = new TrustData { Size = Marshal.SizeOf(typeof(TrustData)), UI = 2, Choice = 1,
            File = Marshal.AllocHGlobal(file.Size), Flags = 0x80 };
        Marshal.StructureToPtr(file, data.File, false);
        try
        {
            if (WinVerifyTrust(new IntPtr(-1), ref action, ref data) != 0) return false;
            using (var cert = new X509Certificate2(X509Certificate.CreateFromSignedFile(path)))
                return cert.GetNameInfo(X509NameType.SimpleName, false) == "Microsoft Corporation"
                    && cert.Subject.Contains("O=Microsoft Corporation,");
        }
        finally
        {
            Marshal.DestroyStructure(data.File, typeof(FileInfoNative));
            Marshal.FreeHGlobal(data.File);
        }
    }

    public static void InstallInto(string folder)
    {
        string file = Path.Combine(folder, Name);
        ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;
        using (var client = new WebClient())
            client.DownloadFile("https://go.microsoft.com/fwlink/p/?LinkId=2124703", file);
        using (File.Open(file, FileMode.Open, FileAccess.Read, FileShare.Read))
        {
            if (!Trusted(file)) throw new InvalidOperationException("Could not verify Microsoft's WebView2 signature. Install WebView2 from Microsoft and retry.");
            int code = Install.Run(file, "/silent /install");
            if (!Present()) throw new InvalidOperationException("WebView2 setup returned " + code + ". Install the Microsoft WebView2 Runtime and retry.");
        }
    }
}
