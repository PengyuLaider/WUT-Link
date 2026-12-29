using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Markup;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using CampusWifi;
using Microsoft.Win32;
using WorkWifi;

namespace WutLink
{
    internal sealed partial class Shell
    {
        public readonly Window View;
        private readonly bool live;
        private readonly DispatcherTimer timer=new DispatcherTimer { Interval=TimeSpan.FromSeconds(4) };
        private readonly string[] sections={"Overview","Campus","Backup","Settings","Remote"};
        private Connection saved=new Connection();
        private string group="Backup", theme="system";
        private bool busy, polling, painting, closed;
        private int current, operationId;

        public Shell(bool live)
        {
            this.live=live;
            var assembly=typeof(Shell).Assembly;
            using(var stream=assembly.GetManifestResourceStream("MainWindow.xaml")) View=(Window)XamlReader.Load(stream);
            using(var stream=assembly.GetManifestResourceStream("WutLink.ico")) View.Icon=BitmapFrame.Create(stream,BitmapCreateOptions.None,BitmapCacheOption.OnLoad);
            string initialMessage="填写本人的校园网账号和密码，再保存并启动。";
            bool firstUse = true;
            if(live) {
                try {
                    string path=Path.Combine(Worker.Data,"theme.txt"); if(File.Exists(path)) theme=File.ReadAllText(path);
                    saved=Connection.Load();
                    firstUse = !File.Exists(Worker.ConfigPath);
                    if(!firstUse) initialMessage="已加载此 Windows 用户的配置。";
                    else if(File.Exists(Path.Combine(Worker.LegacyDir,"wifi-settings.json"))) initialMessage="已读取旧版网络规则。首次启用自动认证时，请填写本机账号。";
                    string startupError=Path.Combine(Worker.Data,"startup-error.txt");
                    if(File.Exists(startupError) && !Worker.Running) initialMessage="上次自启未完成。"+File.ReadAllText(startupError);
                } catch(Exception ex) { initialMessage=ex.GetBaseException().Message; }
            }
            SetTheme(theme,false);
            for(int i=0;i<sections.Length;i++) { int index=i; R("Nav"+sections[i]).Checked+=(s,e)=>Navigate(index); }
            foreach(var pair in new[]{new[]{"Light","light"},new[]{"Dark","dark"},new[]{"SystemTheme","system"}}) {
                string mode=pair[1]; R(pair[0]).Checked+=(s,e)=>{ if(!painting) SetTheme(mode,true); };
            }
            B("ThemeQuick").Click+=(s,e)=>SetTheme((bool)View.Resources["IsNight"]?"light":"dark",true);
            B("GoCampus").Click+=(s,e)=>Navigate(1);
            B("AddNet").Click+=(s,e)=>AddNetwork(E("NewNet").Text);
            E("NewNet").KeyDown+=(s,e)=>{ if(e.Key==Key.Enter) { e.Handled=true; AddNetwork(E("NewNet").Text); } };
            B("Up").Click+=(s,e)=>Move(-1); B("Down").Click+=(s,e)=>Move(1);
            B("DeleteNet").Click+=(s,e)=>{ if(List.SelectedIndex>=0) List.Items.RemoveAt(List.SelectedIndex); SelectionChanged(); };
            List.SelectionChanged+=(s,e)=>SelectionChanged();
            C("SignalFirst").Checked+=(s,e)=>SelectionChanged(); C("SignalFirst").Unchecked+=(s,e)=>SelectionChanged();
            B("PickVisible").Click+=async (s,e)=>await VisibleNetworks();
            C("AutoLogin").Checked+=(s,e)=>EnableAccount(); C("AutoLogin").Unchecked+=(s,e)=>EnableAccount();
            B("Apply").Click+=async (s,e)=>await Save(); B("StopMonitor").Click+=async (s,e)=>{ if(monitorOn) await Stop(); else await Save(); };
            B("Import").Click+=(s,e)=>Import(); B("Export").Click+=(s,e)=>Export();
            B("Manage").Click+=(s,e)=>{ try {
                Process.Start(new ProcessStartInfo(Path.Combine(Environment.SystemDirectory,"msiexec.exe"),"/i "+Program.ProductCode) { UseShellExecute=false });
            } catch(Exception ex){Note(ex.Message);} };
            B("Forget").Click+=async(s,e)=>await Forget();
            Populate(saved.Profile);
            C("AtLogon").IsChecked=saved.AtLogon; C("Recovery").IsChecked=saved.Recover;
            SetupRemotePage(); SetupDashboard();
            try { E("Account").Text=saved.Account(); } catch(Exception ex){initialMessage=ex.GetBaseException().Message;}
            AccountHint();
            ShowStatus(null,false,null); Note(initialMessage); Navigate(firstUse ? 1 : 0);
            View.SourceInitialized+=(s,e)=>PaintWindow();
            if(live) {
                View.Loaded+=async(s,e)=>{ await Refresh(); if(!closed){timer.Start();await Sample();} };
                timer.Tick+=async(s,e)=>{ if(current==0) await Refresh(); else if(current==4) await RefreshRemote(); };
                SystemEvents.UserPreferenceChanged+=PreferenceChanged;
            }
            View.Closing+=(s,e)=>{ if(busy) { e.Cancel=true; Note("正在应用设置，请稍候。"); } };
            View.Closed+=(s,e)=>{ closed=true; timer.Stop(); if(live) SystemEvents.UserPreferenceChanged-=PreferenceChanged; };
        }
        public T Get<T>(string name) where T:class { return (T)View.FindName(name); }
        private Button B(string n){return Get<Button>(n);} private RadioButton R(string n){return Get<RadioButton>(n);}
        private TextBox E(string n){return Get<TextBox>(n);} private CheckBox C(string n){return Get<CheckBox>(n);}
        private TextBlock T(string n){return Get<TextBlock>(n);} private ListBox List { get { return Get<ListBox>("Networks"); } }
        private void Note(string message){T("Notice").Text=message; T("Notice").ToolTip=message;}
        private void Busy(bool value){if(value) operationId++;busy=value; Get<Grid>("Surface").IsEnabled=!value; View.Cursor=value?Cursors.Wait:null;}
        private void EnableAccount(){E("Account").IsEnabled=Get<PasswordBox>("Password").IsEnabled=C("AutoLogin").IsChecked==true;}
        private void PreferenceChanged(object sender,UserPreferenceChangedEventArgs e)
        { if(!closed && theme=="system") View.Dispatcher.BeginInvoke(new Action(()=>PaintWindow())); }

        public void SetTheme(string mode,bool persist)
        {
            if(mode!="light" && mode!="dark") mode="system";
            painting=true;
            try {
                theme=mode; PaintWindow();
                R(mode=="dark"?"Dark":mode=="light"?"Light":"SystemTheme").IsChecked=true;
                if(persist && live) Worker.AtomicWrite(Path.Combine(Worker.Data,"theme.txt"),mode);
            } catch(IOException ex){Note(ex.Message);} finally { painting=false; }
        }
        public void Navigate(int index)
        {
            current=index;
            for(int i=0;i<sections.Length;i++) Get<StackPanel>(sections[i]).Visibility=i==index?Visibility.Visible:Visibility.Collapsed;
            var selected=R("Nav"+sections[index]); if(selected.IsChecked!=true) { selected.IsChecked=true; return; }
            T("PageTitle").Text=new[]{"连接概览","校园网认证","备用 Wi-Fi","设置","UU 远程"}[index];
            T("PageSub").Text=new[]{"当前无线连接与实时流量","只在配置的校园 Wi-Fi 上登录武理认证门户。","按优先级寻找可联网的备用连接。","管理外观、启动方式和可分享的网络配置。","在这台工位电脑上保持 UU 客户端运行。"}[index];
            Get<ScrollViewer>("PageScroll").ScrollToTop(); Transition(index);
            if (index==4 && live) BeginRemoteRefresh();
        }
        private void AccountHint()
        {
            T("AccountHint").Text = String.IsNullOrEmpty(saved.Credential)
                ? "首次启用自动认证需要填写两项。Windows 会为当前用户加密保存账号和密码。"
                : "已在本机加密保存。沿用原账号时可将密码留空。";
        }
        public void Populate(WifiProfile profile)
        {
            E("CampusName").Text=profile.Campus; C("AutoLogin").IsChecked=profile.AutoLogin; E("Wait").Text=profile.WaitSeconds.ToString();
            group=profile.BackupGroup; E("NewNet").Clear(); List.Items.Clear(); foreach(var s in profile.Backups) List.Items.Add(s);
            C("ExportNetworks").IsChecked=false;
            C("OtherSaved").IsChecked=profile.OtherSaved; C("SignalFirst").IsChecked=profile.SignalFirst; SelectionChanged(); EnableAccount();
        }
        public WifiProfile Draft()
        {
            int seconds; if(!Int32.TryParse(E("Wait").Text,out seconds)) throw new InvalidDataException("请填写 30 至 300 之间的认证等待秒数。");
            var value=new WifiProfile {Campus=E("CampusName").Text, AutoLogin=C("AutoLogin").IsChecked==true,
                WaitSeconds=seconds, Backups=List.Items.Cast<string>().ToList(), BackupGroup=group,
                SignalFirst=C("SignalFirst").IsChecked==true, OtherSaved=C("OtherSaved").IsChecked==true};
            value.Validate(); return value;
        }
        private void AddNetwork(string name)
        {
            try {
                WifiProfile.CheckSsid(name);
                if(name==E("CampusName").Text || List.Items.Contains(name)) throw new InvalidDataException("该 Wi-Fi 已在配置中。");
                List.SelectedIndex=List.Items.Add(name); E("NewNet").Clear(); Note("已添加 "+name+"，保存后生效。");
            } catch(Exception ex){Note(ex.GetBaseException().Message);}
        }
        private void Move(int step)
        {
            int from=List.SelectedIndex,to=from+step; if(from<0 || to<0 || to>=List.Items.Count) return;
            var item=List.Items[from]; List.Items.RemoveAt(from); List.Items.Insert(to,item); List.SelectedIndex=to;
        }
        private void SelectionChanged()
        {
            int index=List.SelectedIndex; bool manual=C("SignalFirst").IsChecked!=true;
            B("Up").IsEnabled=manual && index>0; B("Down").IsEnabled=manual && index>=0 && index+1<List.Items.Count; B("DeleteNet").IsEnabled=index>=0;
        }
        private async Task VisibleNetworks()
        {
            try {
                string[] names=await Task.Run(()=>{ using(var wlan=new WlanClient()) return wlan.GetAdapters().SelectMany(a=>wlan.GetAvailableNetworks(a.Id)).OrderByDescending(n=>n.SignalQuality).Select(n=>n.Ssid).Distinct(StringComparer.Ordinal).ToArray(); });
                if(closed) return;
                var menu=new ContextMenu {PlacementTarget=B("PickVisible")};
                foreach(var name in names.Where(n=>n!=E("CampusName").Text && !List.Items.Contains(n))) {
                    string captured=name; var entry=new MenuItem{Header=name.Replace("_","__")}; entry.Click+=(s,e)=>AddNetwork(captured); menu.Items.Add(entry);
                }
                if(menu.Items.Count==0) Note("附近没有更多可添加的已保存网络，也可以手动填写名称。"); else menu.IsOpen=true;
            } catch(Exception ex){Note("读取附近网络失败。可手动添加，或检查 Windows 定位权限。"+ex.GetBaseException().Message);}
        }
        private void Import()
        {
            var dialog=new OpenFileDialog{Filter="校园网配置 (*.json)|*.json",Title="导入网络规则"};
            if(dialog.ShowDialog(View)!=true) return;
            try { Populate(WifiProfile.Load(dialog.FileName)); Navigate(1); Note("已导入网络规则，保存后生效。"); }
            catch(Exception ex){Note(ex.GetBaseException().Message);}
        }
        public string ExportJson()
        {
            var profile = Draft();
            if (C("ExportNetworks").IsChecked != true)
            {
                profile.Backups.Clear();
                profile.BackupGroup = "Backup";
            }
            return profile.ToJson();
        }
        private void Export()
        {
            try {
                string json=ExportJson(); var dialog=new SaveFileDialog{Filter="校园网配置 (*.json)|*.json",FileName="武理校园网配置.json"};
                if(dialog.ShowDialog(View)!=true) return;
                string path=Path.GetFullPath(dialog.FileName);
                if(path.StartsWith(Worker.Data+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase)) throw new InvalidDataException("请将分享配置保存到独立文件夹。");
                Worker.AtomicWrite(path,json);
                Note(C("ExportNetworks").IsChecked==true ? "已导出网络规则和备用 Wi-Fi 名称。" : "已导出校园网规则，备用 Wi-Fi 名称已省略。");
                C("ExportNetworks").IsChecked=false;
            } catch(Exception ex){Note(ex.GetBaseException().Message);}
        }
        private async Task Save()
        {
            try {
                if (E("NewNet").Text.Length > 0) {
                    Navigate(2);
                    Note("请先点击“添加”将 Wi-Fi 放入备用列表，或清空输入框。");
                    E("NewNet").Focus();
                    return;
                }
                var next=new Connection{Profile=Draft(), Recover=C("Recovery").IsChecked==true, AtLogon=C("AtLogon").IsChecked==true, Credential=saved.Credential,
                    KeepUuRemote=C("KeepUuRemote").IsChecked==true, UuLauncher=remoteOverride};
                var password=Get<PasswordBox>("Password");
                if(next.Profile.AutoLogin) {
                    try { using(var secure=password.SecurePassword) next.SetAccount(E("Account").Text.Trim(),secure); }
                    catch { Navigate(1); if(String.IsNullOrWhiteSpace(E("Account").Text)) E("Account").Focus(); else password.Focus(); throw; }
                }
                Busy(true);
                if (next.KeepUuRemote && !(await Task.Run(()=>UuClient.Verify(
                     String.IsNullOrEmpty(next.UuLauncher) ? UuClient.FindLauncher() : next.UuLauncher)))) {
                    Navigate(4);
                    Note("未找到可信的 UU 远程。请指定网易签名的 GameViewer.exe，或取消自动启动。");
                    return;
                }
                bool takeover=next.Recover && await Task.Run(()=>LegacyMonitor.Enabled());
                if(takeover && MessageBox.Show(View,"启用自动恢复将停止并禁用当前账户的旧版 Wi-Fi 监控任务，以免两个程序同时切换网络。继续接管？","接管旧版监控",MessageBoxButton.YesNo,MessageBoxImage.Question)!=MessageBoxResult.Yes) { Note("可在设置中选择只观察模式。"); return; }
                Note("正在应用设置并等待后台就绪…");
                await Task.Run(()=>Worker.Apply(next,takeover));
                saved=next; password.Clear(); AccountHint();
                ShowStatus(null,true,visibleSsid);
                Navigate(current==4 ? 4 : 0); Note("配置已保存，关闭窗口后监控会继续运行。");
            } catch(Exception ex){Note(ex.GetBaseException().Message);} finally{Busy(false);}
            if(current==0) await Refresh();
            if(current==4 && live) await RefreshRemote();
        }
        private async Task Stop()
        {
            try{
                Busy(true);Note("正在停止本次监控…");await Task.Run(()=>Worker.Stop());
                ShowStatus(null,false,visibleSsid);Note("本次监控已停止。下次登录按设置启动。");
            }
            catch(Exception ex){Note(ex.GetBaseException().Message);}finally{Busy(false);} await Refresh();
        }
        private async Task Forget()
        {
            if(MessageBox.Show(View,"清除当前账户的校园网凭据、网络规则、UU 启动设置及运行记录，并停止后台监控？","清除本机配置",MessageBoxButton.YesNo,MessageBoxImage.Question)!=MessageBoxResult.Yes) return;
            try {
                Busy(true); await Task.Run(()=>Worker.Forget()); saved=new Connection(); Populate(saved.Profile); E("Account").Clear(); Get<PasswordBox>("Password").Clear();
                C("AtLogon").IsChecked=true; C("Recovery").IsChecked=true; ResetRemotePage(); AccountHint(); ShowStatus(null,false,visibleSsid); Note("已清除本机配置和凭据。");
            } catch(Exception ex){Note(ex.GetBaseException().Message);} finally{Busy(false);}
        }
        private async Task Refresh()
        {
            if(busy || polling || closed) return; polling=true;
            int request=operationId;
            try {
                var snapshot=await Task.Run(()=> {
                    bool running=Worker.Running; var status=running?Worker.Status():null;
                    string ssid=null;
                    if(!running) { using(var wlan=new WlanClient()) ssid=wlan.GetAdapters().Where(a=>a.State==WlanClient.InterfaceState.Connected).Select(a=>a.Ssid).FirstOrDefault(); }
                    return Tuple.Create(status,running,ssid);
                });
                if(!closed && !busy && request==operationId) ShowStatus(snapshot.Item1,snapshot.Item2,snapshot.Item3);
            } catch(Exception ex){if(!closed && !busy && request==operationId) {
                bool active=monitorOn;
                try { active=Worker.Running; } catch (Exception) {}
                ShowStatus(null,active,null);
                T("StatusDetail").Text="暂时无法读取连接状态。"+ex.GetBaseException().Message;
            }}
            finally{polling=false;}
        }
        public void ShowStatus(Dictionary<string,object> data,bool running,string currentSsid)
        {
            string code=Worker.Field(data,"state"), detail=Worker.Field(data,"detail"), ssid=Worker.Field(data,"ssid");
            if(ssid=="") ssid=currentSsid??"";
            string title=running?"正在检测":"监控未启动", explanation=running?"等待后台更新网络状态。":"配置校园网后，点击“保存并启动”。";
            switch(code) {
                case "Online": title="已联网"; explanation="网络连接正常。远程会话请在客户端内确认。"; break;
                case "CheckingInternet": title="正在检测连接"; explanation="正在通过当前 Wi-Fi 检测能否上网。"; break;
                case "WaitingForCampusLogin":
                    title="等待校园网认证";
                    if(detail=="Submitted") explanation="已提交门户登录，正在确认能否上网。";
                    else if(detail=="Cooldown") explanation="近期已尝试登录，请检查设备名额。两次尝试至少间隔 5 分钟。";
                    else if(detail=="ManualLogin" || detail=="NoCredential") explanation="可通过 Windows 的 Wi-Fi 通知登录，或在校园网认证中保存本机账号。";
                    else if(detail=="SignInUnavailable") explanation="本次自动提交未完成，认证等待超时后将按配置寻找备用网络。";
                    else explanation="正在等待当前连接返回武理认证页。"; break;
                case "Switching": title="正在切换"; explanation="正在尝试 "+Worker.Field(data,"switchingTo");break;
                case "Disconnected":title="Wi-Fi 已断开";explanation="等待无线网卡恢复或寻找可用的工作 Wi-Fi。";break;
                case "NoInternet":title="暂时无法上网";explanation="连续三次互联网检测失败。自动恢复模式会按备用规则重连。";break;
                case "WaitingForWorkWifi":title="等待工作网络";explanation="连接校园网或列表中的备用 Wi-Fi 后会开始检测互联网。";break;
                case "MonitorError":title="需要检查";explanation=detail.Contains("0x00000005")?"Windows 拒绝了 Wi-Fi 查询，请检查位置服务和桌面应用访问权限。":detail;break;
            }
            if(running && Worker.Field(data,"failoverEnabled")=="False") explanation="只观察模式。"+explanation;
            T("CurrentSsid").Text=ssid!=""?ssid:(running?"等待连接":"尚未接管"); T("CurrentSsid").ToolTip=ssid;
            T("StatusTitle").Text=title; Get<System.Windows.Shapes.Ellipse>("StatusDot").SetResourceReference(System.Windows.Shapes.Shape.FillProperty,code=="Online"?"OK":"Idle");
            T("NetworkType").Text=saved.Profile.NetworkTypeLabel(ssid,data);
            T("InternetAccess").Text=WifiProfile.InternetLabel(ssid,data);
            T("WorkStatus").Text=saved.Profile.WorkLabel(ssid,data);
            DateTimeOffset at; T("LastCheck").Text=DateTimeOffset.TryParse(Worker.Field(data,"updatedAt"),out at)?at.ToLocalTime().ToString("HH:mm:ss"):"—";
            T("StatusDetail").Text=explanation; T("StatusDetail").ToolTip=explanation;
            ShowHome(running,ssid,code,Worker.Field(data,"failoverEnabled"));
        }
    }
}
