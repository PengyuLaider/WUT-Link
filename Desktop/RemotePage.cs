using System;
using System.Collections.Generic;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Shapes;
using Microsoft.Win32;
using WorkWifi;

namespace WutLink
{
    internal sealed partial class Shell
    {
        private string remoteOverride = "";
        private bool remotePolling;

        private void SetupRemotePage()
        {
            ResetRemotePage();
            var login=C("AtLogon");
            var mirror=C("UuAtLogon");
            mirror.IsChecked=login.IsChecked;
            login.Checked+=(s,e)=>mirror.IsChecked=true;
            login.Unchecked+=(s,e)=>mirror.IsChecked=false;
            mirror.Checked+=(s,e)=>login.IsChecked=true;
            mirror.Unchecked+=(s,e)=>login.IsChecked=false;
            B("GoRemote").Click+=(s,e)=>Navigate(4);
            B("DetectUu").Click+=async(s,e)=>{
                remoteOverride="";
                ShowRemotePath(await Task.Run(()=>UuClient.FindLauncher()));
                Note("已选择自动识别，保存后生效。");
            };
            B("PickUu").Click+=(s,e)=>{
                var dialog = new OpenFileDialog {Filter="UU 远程启动器|GameViewer.exe",
                    Title="选择网易 UU 远程的 GameViewer.exe",CheckFileExists=true,Multiselect=false};
                if (dialog.ShowDialog(View)!=true) return;
                string selected=UuClient.Normalize(dialog.FileName);
                if (selected=="") { Note("请在本地磁盘中选择 GameViewer.exe。"); return; }
                remoteOverride=selected; ShowRemotePath(selected); Note("启动路径将在保存时校验签名。");
            };
            B("PauseUu").Click+=async(s,e)=>{
                try {
                    bool pause=UuMonitor.PauseUntil(Worker.Data)<=DateTimeOffset.Now;
                    Worker.PauseUu(pause);
                    Note(pause?"已暂停自动启动一小时。可手动退出 UU，Wi-Fi 仍在监控。":"已恢复自动启动，下一次检查时生效。");
                    await RefreshRemote();
                } catch(Exception ex) { Note(ex.GetBaseException().Message); }
            };
        }

        private void ResetRemotePage()
        {
            C("KeepUuRemote").IsChecked=saved.KeepUuRemote;
            remoteOverride=saved.UuLauncher;
            ShowRemotePath(remoteOverride);
            ShowRemote(null,false,false,DateTimeOffset.MinValue,"");
        }

        private void ShowRemotePath(string path)
        {
            E("UuPath").Text=String.IsNullOrEmpty(path)?"未检测到启动程序":path;
            E("UuPath").ToolTip=E("UuPath").Text;
            E("UuPath").ScrollToHome();
            T("UuPathHint").Text=(remoteOverride==""?"自动识别":"手动指定")+" · 仅启动经网易签名的 GameViewer.exe，路径不随网络配置导出。";
        }

        private async void BeginRemoteRefresh() { await RefreshRemote(); }

        private async Task RefreshRemote()
        {
            if (!live || remotePolling || busy || closed) return;
            remotePolling=true;
            try {
                var snapshot=await Task.Run(()=>{
                    var data=Worker.UuStatus();
                    return Tuple.Create(data,Worker.Running,UuMonitor.PauseUntil(Worker.Data),
                                        UuClient.Observe(),UuClient.FindLauncher());
                });
                if (closed || busy) return;
                ShowRemotePath(remoteOverride==""?snapshot.Item5:remoteOverride);
                ShowRemote(snapshot.Item1,saved.KeepUuRemote,snapshot.Item2,snapshot.Item3,snapshot.Item4);
            } catch (Exception) {
                if (!closed) { T("UuState").Text="等待更新"; T("UuDetail").Text="暂时无法确认本机状态。"; }
            } finally { remotePolling=false; }
        }

        private static string RemoteLabel(string state)
        {
            switch (state) {
                case "Running": return "运行中";
                case "Missing": return "未运行";
                case "Paused": return "已暂停";
                case "Confirming": return "正在复查";
                case "Starting": return "已请求启动";
                case "Cooldown": return "等待重试";
                case "Limited": return "重试已限速";
                case "NotFound": return "未找到程序";
                case "Untrusted": return "签名校验失败";
                case "Failed": return "启动失败";
                case "Unknown": return "状态未知";
                default: return "等待检测";
            }
        }

        public void ShowRemote(Dictionary<string,object> data,bool enabled,bool monitorRunning,
                               DateTimeOffset pausedUntil,string process)
        {
            bool active=enabled && monitorRunning;
            bool paused=pausedUntil>DateTimeOffset.Now;
            string state=Worker.Field(data,"state");
            string info;
            if (paused && enabled) {
                state="Paused"; info="自动启动已暂停至 "+pausedUntil.ToLocalTime().ToString("HH:mm")+"，不影响正在运行的 UU。";
            } else if (!active) {
                state=process;
                info=enabled?"本次监控已停止。保存并启动后恢复检查。":"自动启动未启用。勾选并保存后，关闭助手窗口仍会继续检查。";
            } else {
                if (state=="Paused") state="";
                string issue=state=="Cooldown" || state=="Limited" ? Worker.Field(data,"lastResult") : state;
                switch (issue) {
                    case "Running": info="已检测到 UU 客户端。实际远程连接状态请在 UU 内确认。"; break;
                    case "NotFound": info="未找到启动器。请检查安装目录或重新选择程序。"; break;
                    case "Untrusted": info="没有通过网易签名校验，已阻止本次启动。"; break;
                    case "Failed": info="启动请求失败，请检查安装情况与用户权限。"; break;
                    case "Confirming": info="客户端暂未运行，正在等待下一次检查。"; break;
                    case "Starting": info="已请求启动，正在等待主程序运行。"; break;
                    case "Unknown": info="暂时无法确认当前会话的客户端状态，本次不启动。"; break;
                    default: info="等待后台报告 UU 进程状态。"; break;
                }
                if (state=="Cooldown" || state=="Limited") {
                    if (issue=="Starting") info="已请求过启动，客户端尚未稳定运行。";
                    info+=" 约 "+Worker.Field(data,"retryIn")+" 秒后重试。";
                }
            }
            T("UuState").Text=RemoteLabel(state);
            T("HomeRemote").Text=enabled?RemoteLabel(state):"未启用";
            Get<Ellipse>("UuDot").SetResourceReference(Ellipse.FillProperty,state=="Running"?"OK":"Idle");
            T("UuDetail").Text=info;
            B("PauseUu").IsEnabled=active || (enabled && paused);
            B("PauseUu").Content=paused?"立即恢复":"暂停 1 小时";
            DateTimeOffset last;
            T("UuLastStart").Text=active && DateTimeOffset.TryParse(Worker.Field(data,"lastStart"), out last)
                ? "本次监控已发起 "+Worker.Field(data,"launches")+" 次启动 · 最近一次 "+last.ToLocalTime().ToString("MM-dd HH:mm:ss")
                : "本次监控尚未发起自动启动";
        }
    }
}
