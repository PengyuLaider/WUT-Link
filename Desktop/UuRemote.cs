using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Runtime.InteropServices;
using System.Security.Cryptography.X509Certificates;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;
using Microsoft.Win32;

namespace WorkWifi
{
    // No dependence on the WLAN probes or on an active remote connection.
    // Seconds come from a monotonic clock. A paused or uncertain check breaks
    // the consecutive-miss sequence, without removing the launch history.
    public sealed class UuRestartPolicy
    {
        private double? missingAt;
        private double notBefore;
        private readonly Queue<double> attempts = new Queue<double>();
        public int RetryIn { get; private set; }

        public string LastResult { get; private set; }
        public int Launches { get; private set; }

        public string Poll(double now, string observation, Func<string> launch)
        {
            RetryIn = 0;
            if (observation != "Missing") {
                missingAt = null;
                return observation;
            }
            if (!missingAt.HasValue) missingAt = now;
            while (attempts.Count > 0 && now - attempts.Peek() >= 600) attempts.Dequeue();
            double next = Math.Max(missingAt.Value + 10, notBefore);
            if (attempts.Count >= 3) next = Math.Max(next, attempts.Peek() + 600);
            RetryIn = (int)Math.Ceiling(Math.Max(0, next - now));
            if (RetryIn > 0)
                return attempts.Count >= 3 ? "Limited" : now < notBefore ? "Cooldown" : "Confirming";
            missingAt = null;
            string result;
            try { result=launch(); }
            catch (Exception) { result="Failed"; }
            if (result=="Running" || result=="Unknown" || result=="Paused") return result;
            attempts.Enqueue(now);
            notBefore = now + 60;
            LastResult=result;
            if (result=="Starting") Launches++;
            return result;
        }
    }

    public static class UuClient
    {
        private const string Image = "GameViewer.exe";
        private const string Uninstall = @"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\GameViewer";
        private const string Publisher = "NetEase (Hangzhou) Network Co., Ltd";

        // Never use a command line from a registry value or a shortcut.
        public static string Normalize(string name)
        {
            if (String.IsNullOrWhiteSpace(name)) return "";
            try {
                name = name.Trim().Trim('"');
                if (name.Length < 4 || !Char.IsLetter(name[0]) || name[1] != ':' || name[2] != '\\' ||
                    name.IndexOf(':', 2) >= 0 || name.IndexOf('"') >= 0) return "";
                string path = Path.GetFullPath(name);
                if (!String.Equals(Path.GetFileName(path), Image, StringComparison.OrdinalIgnoreCase) ||
                    new DriveInfo(Path.GetPathRoot(path)).DriveType != DriveType.Fixed) return "";
                var dir = Directory.GetParent(path);
                if (dir != null && dir.Parent != null && dir.Name.Equals("bin",StringComparison.OrdinalIgnoreCase)) {
                    string root = Path.Combine(dir.Parent.FullName, Image);
                    if (File.Exists(root)) path = root;
                }
                return path;
            } catch (Exception) { return ""; }
        }

        public static string FindLauncher()
        {
            foreach (var hive in new[]{RegistryHive.CurrentUser, RegistryHive.LocalMachine})
            foreach (var view in new[]{RegistryView.Registry64, RegistryView.Registry32}) {
                try {
                    using (var baseKey = RegistryKey.OpenBaseKey(hive, view))
                    using (var key = baseKey.OpenSubKey(Uninstall)) {
                        if (key == null) continue;
                        string icon = (key.GetValue("DisplayIcon") as string ?? "").Trim();
                        if (icon.EndsWith(",0",StringComparison.Ordinal)) icon = icon.Substring(0,icon.Length-2);
                        string path = Normalize(icon);
                        if (File.Exists(path)) return path;
                    }
                } catch (Exception) { }
            }
            string active;
            if (Observe(out active) == "Running" && File.Exists(active)) return active;
            foreach (var folder in new[]{Environment.SpecialFolder.ProgramFiles,Environment.SpecialFolder.ProgramFilesX86,
                                           Environment.SpecialFolder.LocalApplicationData}) {
                string path = Normalize(Path.Combine(Environment.GetFolderPath(folder), @"Netease\GameViewer", Image));
                if (File.Exists(path)) return path;
            }
            return "";
        }

        public static string Observe(out string launcher)
        {
            launcher = "";
            bool uncertain = false;
            int session;
            using (var self = Process.GetCurrentProcess()) session = self.SessionId;
            if (session == 0) return "Unknown";
            // The launcher hands off to bin\GameViewer.exe. The server, service
            // and health process can outlive that client, even in this session.
            foreach (var process in Process.GetProcessesByName("GameViewer")) {
                using (process) {
                    try {
                        if (process.SessionId != session || process.HasExited) continue;
                        string path = Normalize(process.MainModule.FileName);
                        if (path != "") launcher = path; else uncertain = true;
                    } catch (Exception) { uncertain = true; }
                }
            }
            if (launcher != "") return "Running";
            return uncertain ? "Unknown" : "Missing";
        }

        public static string Observe()
        {
            string unused;
            return Observe(out unused);
        }

        [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)]
        private struct FileInfoTrust
        {
            public uint Size;
            [MarshalAs(UnmanagedType.LPWStr)] public string Path;
            public IntPtr Handle, KnownSubject;
        }
        [StructLayout(LayoutKind.Sequential)]
        private struct TrustData
        {
            public uint Size;
            public IntPtr Policy, Sip;
            public uint Ui, Revoke, Choice;
            public IntPtr File;
            public uint Action;
            public IntPtr State, Url;
            public uint Flags, Context;
            public IntPtr Signature;
        }
        [DllImport("wintrust.dll", ExactSpelling=true)]
        private static extern int WinVerifyTrust(IntPtr parent, ref Guid action, ref TrustData data);

        private static bool Trusted(string path, FileStream locked)
        {
            // WINTRUST_ACTION_GENERIC_VERIFY_V2. No UI, no online certificate
            // lookups while Wi-Fi is down. Reject any nonzero trust result.
            var action = new Guid("00AAC56B-CD44-11d0-8CC2-00C04FC295EE");
            var file = new FileInfoTrust {Size=(uint)Marshal.SizeOf(typeof(FileInfoTrust)), Path=path,
                                         Handle=locked.SafeFileHandle.DangerousGetHandle()};
            var data = new TrustData {Size=(uint)Marshal.SizeOf(typeof(TrustData)), Ui=2, Choice=1,
                                      File=Marshal.AllocHGlobal((int)file.Size), Flags=0x1000};
            try {
                Marshal.StructureToPtr(file, data.File, false);
                try {
                    if (WinVerifyTrust(new IntPtr(-1),ref action,ref data) != 0) return false;
                } finally { Marshal.DestroyStructure(data.File, typeof(FileInfoTrust)); }
            } finally { Marshal.FreeHGlobal(data.File); }
            var info = FileVersionInfo.GetVersionInfo(path);
            using (var cert = X509Certificate.CreateFromSignedFile(path))
            using (var signer = new X509Certificate2(cert)) {
                return String.Equals(signer.GetNameInfo(X509NameType.SimpleName,false),Publisher,StringComparison.OrdinalIgnoreCase) &&
                       String.Equals(info.CompanyName,"NetEase",StringComparison.OrdinalIgnoreCase) &&
                       String.Equals(info.OriginalFilename,Image,StringComparison.OrdinalIgnoreCase);
            }
        }

        public static bool Verify(string path)
        {
            path = Normalize(path);
            if (!File.Exists(path)) return false;
            try {
                using (var file = File.Open(path,FileMode.Open,FileAccess.Read,FileShare.Read))
                    return Trusted(path,file);
            } catch (Exception) { return false; }
        }

        internal static string Launch(string configured, Func<bool> allowed)
        {
            string path = String.IsNullOrEmpty(configured) ? FindLauncher() : Normalize(configured);
            if (!File.Exists(path)) return "NotFound";
            using (var file = File.Open(path,FileMode.Open,FileAccess.Read,FileShare.Read)) {
                if (!Trusted(path,file)) return "Untrusted";
                string observed = Observe();
                if (observed != "Missing") return observed;
                if (!allowed()) return "Paused";
                // Start the installed desktop client normally as the signed-in
                // user. No service control, extra arguments or remote settings.
                var info = new ProcessStartInfo(path) {UseShellExecute=false,
                    WorkingDirectory=Path.GetDirectoryName(path)};
                using (var child=Process.Start(info)) return child != null ? "Starting" : "Failed";
            }
        }
    }

    public sealed class UuMonitor : IDisposable
    {
        private readonly string directory, instance, launcher;
        private readonly Timer timer;
        private readonly Stopwatch clock = Stopwatch.StartNew();
        private readonly UuRestartPolicy policy = new UuRestartPolicy();
        private volatile bool stopped;
        private string lastStart = "";
        private readonly string executable;

        public UuMonitor(string directory, string instance, string launcher)
        {
            this.directory=directory; this.instance=instance; this.launcher=launcher;
            executable=Path.Combine(Path.GetDirectoryName(typeof(UuMonitor).Assembly.Location),"WutLink.exe");
            timer = new Timer(Tick, null, Timeout.Infinite, Timeout.Infinite);
            timer.Change(0,Timeout.Infinite);
        }

        private bool Active()
        {
            return !stopped && File.Exists(executable) &&
                File.ReadAllText(Path.Combine(directory,"run.id")) == instance;
        }
        public static DateTimeOffset PauseUntil(string directory)
        {
            string path=Path.Combine(directory,"uu-pause.txt");
            DateTimeOffset at;
            if (File.Exists(path) && DateTimeOffset.TryParseExact(File.ReadAllText(path),"o",
                CultureInfo.InvariantCulture,DateTimeStyles.None,out at)) return at;
            return DateTimeOffset.MinValue;
        }
        private bool Allowed() { return Active() && PauseUntil(directory) <= DateTimeOffset.Now; }

        private void WriteState(string state)
        {
            if (!Active()) return;
            string path=Path.Combine(directory,"uu-status.json");
            string tmp=path+"."+instance+".tmp";
            var json=new JavaScriptSerializer().Serialize(new {
                instanceKey=instance, updatedAt=DateTimeOffset.Now.ToString("o"), state=state,
                retryIn=policy.RetryIn, launches=policy.Launches, lastStart=lastStart, lastResult=policy.LastResult
            });
            try {
                File.WriteAllText(tmp,json,new UTF8Encoding(false));
                if (File.Exists(path)) File.Replace(tmp,path,null); else File.Move(tmp,path);
            } finally { File.Delete(tmp); }
        }

        private void Tick(object ignored)
        {
            try {
                if (!Active()) return;
                string state = policy.Poll(clock.Elapsed.TotalSeconds,Allowed() ? UuClient.Observe() : "Paused",
                    ()=>UuClient.Launch(launcher,Allowed));
                if (state=="Starting") lastStart=DateTimeOffset.Now.ToString("o");
                WriteState(state);
            } catch (Exception) {
                try { WriteState("Unknown"); } catch (Exception) { }
            } finally {
                if (!stopped) try { timer.Change(10000,Timeout.Infinite); } catch (ObjectDisposedException) { }
            }
        }
        public void Dispose()
        {
            stopped=true;
            using (var finished=new ManualResetEvent(false)) {
                if (timer.Dispose(finished)) finished.WaitOne();
            }
        }
    }
}
