using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security;
using System.Threading;
using System.Web.Script.Serialization;
using System.Windows;
using CampusWifi;
using WorkWifi;

[assembly: AssemblyTitle("WUT Link · 武理校园网助手")]
[assembly: AssemblyCompany("WUT Link Community")]
[assembly: AssemblyProduct("WUT Link")]
[assembly: AssemblyVersion("2.2.0.0")]
[assembly: AssemblyFileVersion("2.2.0.0")]
namespace WutLink
{
    internal static class Program
    {
        public const string ProductCode="{87963588-0473-4CBB-A557-CDF1B330A742}";
        [STAThread]
        private static int Main(string[] args)
        {
            bool graphical=args.Length==0;
            try
            {
                if(args.Length==1 && args[0]=="--startup") { Worker.AtLogon(); return 0; }
                if(args.Length==1 && args[0]=="--stop") { if(Directory.Exists(Worker.Data)) Worker.Stop(); return 0; }
                if(args.Length==2 && args[0]=="--diagnostics") { Worker.AtomicWrite(args[1],Diagnostic()); return 0; }
                if(!graphical) return 2;
                bool first;
                using(var instance=new Mutex(true,@"Local\WutLink.Desktop.V2",out first))
                {
                    if(!first) {
                        foreach(var other in Process.GetProcessesByName("WutLink"))
                            using(other) if(other.MainWindowHandle!=IntPtr.Zero) { ShowWindowAsync(other.MainWindowHandle,9); SetForegroundWindow(other.MainWindowHandle); break; }
                        return 0;
                    }
                    var application=new Application();
                    var shell=new Shell(true);
                    return application.Run(shell.View);
                }
            }
            catch(Exception ex)
            {
                if(graphical) MessageBox.Show(ex.GetBaseException().Message,"WUT Link",MessageBoxButton.OK,MessageBoxImage.Error);
                else if(args.Length==1 && args[0]=="--startup") {
                    try { Worker.AtomicWrite(Path.Combine(Worker.Data,"startup-error.txt"),ex.GetBaseException().Message); } catch(IOException) { }
                }
                else if(args.Length==2 && args[0]=="--diagnostics") {
                    try { Worker.AtomicWrite(args[1],new JavaScriptSerializer().Serialize(new { error=ex.GetBaseException().Message })); } catch(IOException) { }
                }
                return 1;
            }
        }
        public static string Diagnostic()
        {
            bool protection=false;
            using(var secret=new SecureString()) {
                secret.AppendChar('x'); secret.MakeReadOnly();
                var encoded=UserSecret.Seal("offline-check",secret);
                using(var decoded=UserSecret.Open(encoded))
                    protection=decoded.UserName=="offline-check" && new System.Net.NetworkCredential("",decoded.Password).Password=="x";
            }
            string wlan="可用"; int count=0;
            try { using(var client=new WlanClient()) count=client.GetAdapters().Length; }
            catch(Exception ex){wlan=ex.GetBaseException().Message;}
            var edge=new[]{Environment.SpecialFolder.ProgramFilesX86,Environment.SpecialFolder.ProgramFiles}.Any(f=>File.Exists(Path.Combine(Environment.GetFolderPath(f),@"Microsoft\Edge\Application\msedge.exe")));
            return new JavaScriptSerializer().Serialize(new { version=typeof(Program).Assembly.GetName().Version.ToString(3), windows=Environment.OSVersion.Version.ToString(),
                wifi=wlan, wirelessAdapters=count, edge=edge, powershell=File.Exists(Path.Combine(Environment.SystemDirectory,@"WindowsPowerShell\v1.0\powershell.exe")),
                curl=File.Exists(Path.Combine(Environment.SystemDirectory,"curl.exe")), userEncryption=protection,
                runtimeFiles=new[]{"Watch-Wifi.ps1","Network-Settings.ps1","Whut-Portal.ps1","Wut.Wlan.dll"}.All(x=>File.Exists(Path.Combine(Worker.InstallDir,x))) });
        }
        [System.Runtime.InteropServices.DllImport("user32.dll")] private static extern bool ShowWindowAsync(IntPtr window,int command);
        [System.Runtime.InteropServices.DllImport("user32.dll")] private static extern bool SetForegroundWindow(IntPtr window);
    }
}
