using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Security.Cryptography;
using System.Web.Script.Serialization;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Markup;
using System.Windows.Media.Imaging;
using System.Threading.Tasks;

[assembly: AssemblyTitle("WUT Link 安装程序")]
[assembly: AssemblyCompany("WUT Link Community")]
[assembly: AssemblyVersion("2.1.0.0")]
namespace WutLink
{
    internal static class Setup
    {
        private static string Package { get { return Path.Combine(AppDomain.CurrentDomain.BaseDirectory, Release.PackageName); } }
        private static FileStream VerifiedPackage()
        {
            FileStream file=File.Open(Package,FileMode.Open,FileAccess.Read,FileShare.Read);
            try {
                using(var hash=SHA256.Create()) {
                    string digest=BitConverter.ToString(hash.ComputeHash(file)).Replace("-","");
                    if(!String.Equals(digest,Release.Sha256,StringComparison.OrdinalIgnoreCase)) throw new InvalidDataException("安装包与该版本的校验值不一致，请重新完整解压分享包。");
                }
                return file;
            } catch { file.Dispose(); throw; }
        }
        internal static ProcessStartInfo InstallCommand(bool machine,bool quiet)
        {
            return new ProcessStartInfo {
                FileName=Path.Combine(Environment.SystemDirectory,"msiexec.exe"),
                Arguments="/i \""+Package+"\" "+(quiet?"/qn ":"/passive ")+
                    (machine?"ALLUSERS=1 MSIINSTALLPERUSER=\"\"":"ALLUSERS=2 MSIINSTALLPERUSER=1")+" REBOOT=ReallySuppress",
                WorkingDirectory=AppDomain.CurrentDomain.BaseDirectory,UseShellExecute=true,Verb=machine?"runas":"open"
            };
        }
        private static int Install(bool machine,bool quiet)
        {
            using(VerifiedPackage())
            using(var child=Process.Start(InstallCommand(machine,quiet))) { child.WaitForExit();return child.ExitCode; }
        }
        [STAThread]
        private static int Main(string[] args)
        {
            try {
                if(args.Length==2 && args[0]=="--inspect") {
                    using(VerifiedPackage()) {
                        var user=InstallCommand(false,true);var machine=InstallCommand(true,false);
                        File.WriteAllText(args[1],new JavaScriptSerializer().Serialize(new {payload=Release.PackageName,sha256=Release.Sha256,
                            userArguments=user.Arguments,machineArguments=machine.Arguments,machineVerb=machine.Verb,engine=machine.FileName}));
                    }
                    return 0;
                }
                if(args.Length==1 && args[0]=="--install-user-quiet") return Install(false,true);
                if(args.Length!=0) return 2;
                var app=new Application();
                var view=CreateView(); return app.Run(view);
            } catch(Exception ex) {
                if(args.Length==0) MessageBox.Show(ex.GetBaseException().Message,"WUT Link 安装程序",MessageBoxButton.OK,MessageBoxImage.Error);
                return 1;
            }
        }
        internal static Window CreateView()
        {
            var a=typeof(Setup).Assembly; Window view;
            using(var stream=a.GetManifestResourceStream("Setup.xaml")) view=(Window)XamlReader.Load(stream);
            using(var stream=a.GetManifestResourceStream("WutLink.ico")) view.Icon=BitmapFrame.Create(stream,BitmapCreateOptions.None,BitmapCacheOption.OnLoad);
            Appearance.Paint(view,"system");view.SourceInitialized+=(s,e)=>Appearance.Paint(view,"system");
            var go=(Button)view.FindName("Install");var message=(TextBlock)view.FindName("Message");
            var machine=(RadioButton)view.FindName("Machine");var user=(RadioButton)view.FindName("User");
            bool working=false,complete=false;
            view.Closing+=(s,e)=>{ if(working)e.Cancel=true; };
            go.Click+=async(s,e)=> {
                if(complete){view.Close();return;}
                working=true;go.IsEnabled=user.IsEnabled=machine.IsEnabled=false;
                bool all=machine.IsChecked==true;
                message.Text=all?"正在请求 Windows 管理员授权…":"正在安装…";
                try {
                    int code=await Task.Run(()=>Install(all,false));
                    if(code==0 || code==3010) {
                        complete=true;go.Content="完成";
                        message.Text=code==0?"安装完成。请从开始菜单打开 WUT Link。":"安装完成。请按 Windows 提示重启以完成更新。";
                    } else {message.Text=code==1602?"已取消安装。":"Windows Installer 返回错误 "+code+"。";}
                } catch(System.ComponentModel.Win32Exception ex){message.Text=ex.NativeErrorCode==1223?"已取消管理员授权。":ex.Message;}
                  catch(Exception ex){message.Text=ex.GetBaseException().Message;}
                finally { working=false;go.IsEnabled=true;user.IsEnabled=machine.IsEnabled=!complete; }
            };
            return view;
        }
    }
}
