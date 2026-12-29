using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Runtime.InteropServices;
using System.Security;
using System.Security.Principal;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;
using CampusWifi;
using WorkWifi;

namespace WutLink
{
    internal sealed class Connection
    {
        public WifiProfile Profile = new WifiProfile();
        public string Credential = "";
        public bool AtLogon = true, Recover = true;
        public bool KeepUuRemote;
        public string UuLauncher = "";

        public string Serialize()
        {
            var json = new JavaScriptSerializer();
            return json.Serialize(new { version = 1, profile = json.DeserializeObject(Profile.ToJson()),
                credential = Credential, atLogon = AtLogon, recover = Recover,
                keepUuRemote = KeepUuRemote, uuLauncher = UuLauncher });
        }
        public static Connection Load()
        {
            var value = new Connection();
            if (!File.Exists(Worker.ConfigPath))
            {
                string previous = Path.Combine(Worker.LegacyDir, "wifi-settings.json");
                if (File.Exists(previous)) value.Profile = WifiProfile.Load(previous);
                return value;
            }
            var json = new JavaScriptSerializer();
            var doc = json.Deserialize<Dictionary<string, object>>(File.ReadAllText(Worker.ConfigPath));
            if (doc == null || !doc.ContainsKey("version") || !Object.Equals(doc["version"], 1))
                throw new InvalidDataException("本机配置版本无法识别。");
            value.Profile = WifiProfile.FromJson(json.Serialize(doc["profile"]));
            value.Credential = (string)doc["credential"] ?? "";
            value.Recover = (bool)doc["recover"]; value.AtLogon = (bool)doc["atLogon"];
            value.KeepUuRemote = doc.ContainsKey("keepUuRemote") && Object.Equals(doc["keepUuRemote"], true);
            value.UuLauncher = Worker.Field(doc,"uuLauncher");
            return value;
        }
        public string Account()
        {
            if (String.IsNullOrEmpty(Credential)) return "";
            using (var record = UserSecret.Open(Credential)) return record.UserName;
        }
        public void SetAccount(string user, SecureString secret)
        {
            if (secret.Length != 0)
            {
                if (String.IsNullOrWhiteSpace(user)) throw new InvalidDataException("请填写校园网账号。");
                Credential = UserSecret.Seal(user, secret);
            }
            else if (Recover && Profile.AutoLogin && (String.IsNullOrWhiteSpace(user) || user != Account()))
                throw new InvalidDataException("自动认证需要本机使用者的校园网账号和密码。");
        }
    }

    internal static class Worker
    {
        public static readonly string InstallDir = Path.GetDirectoryName(typeof(Worker).Assembly.Location);
        private static string Local { get { return Environment.GetEnvironmentVariable("LOCALAPPDATA") ?? Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData); } }
        public static string Data { get { return Path.Combine(Local, "WutLink"); } }
        public static string LegacyDir { get { return Path.Combine(Local, "WorkWifiFailover"); } }
        public static string ConfigPath { get { return Path.Combine(Data,"connection.json"); } }
        private static string TokenPath { get { return Path.Combine(Data, "run.id"); } }

        public static void AtomicWrite(string path, string text)
        {
            string dir = Path.GetDirectoryName(Path.GetFullPath(path));
            Directory.CreateDirectory(dir);
            string temp = Path.Combine(dir, "." + Guid.NewGuid().ToString("N") + ".tmp");
            try {
                File.WriteAllText(temp, text, new UTF8Encoding(false));
                if (File.Exists(path)) File.Replace(temp, path, null); else File.Move(temp, path);
            } finally { File.Delete(temp); }
        }
        private static bool Locked(string path)
        {
            if (!File.Exists(path)) return false;
            try { using (File.Open(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite)) return false; }
            catch (IOException e) { if ((e.HResult & 65535) == 32 || (e.HResult & 65535) == 33) return true; throw; }
        }
        public static bool Running { get { return Locked(Path.Combine(Data, "watch.lock")); } }
        private static FileStream ControlLock()
        {
            Directory.CreateDirectory(Data);
            var until = Stopwatch.StartNew();
            while (true)
            {
                try { return File.Open(Path.Combine(Data, "control.lock"), FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None); }
                catch (IOException) { if (until.Elapsed.TotalSeconds >= 40) throw; Thread.Sleep(120); }
            }
        }
        private static void StopInside()
        {
            AtomicWrite(TokenPath, Guid.NewGuid().ToString("N"));
            var wait = Stopwatch.StartNew();
            while (Running)
            {
                if (wait.Elapsed.TotalSeconds > 55) throw new TimeoutException("后台仍在结束本次网络操作，请稍后重试。");
                Thread.Sleep(150);
            }
        }
        public static void Stop() { using (ControlLock()) StopInside(); }

        private static void StartInside(Connection config)
        {
            if (config.Recover && Locked(Path.Combine(LegacyDir, "watch.lock")))
                throw new InvalidOperationException("旧版工具仍在监控，请在旧版中停止监控并取消自启，或使用只观察模式。");
            string key = Guid.NewGuid().ToString("N");
            AtomicWrite(TokenPath, key);
            string shell = Path.Combine(Environment.SystemDirectory, @"WindowsPowerShell\v1.0\powershell.exe");
            var info = new ProcessStartInfo(shell) {
                Arguments = "-NoLogo -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File \"" +
                    Path.Combine(InstallDir, "Watch-Wifi.ps1") + "\" -InstanceKey " + key +
                    (config.Recover ? " -EnableFailover" : ""),
                WorkingDirectory = InstallDir, UseShellExecute = false, CreateNoWindow = true
            };
            using (var process = Process.Start(info))
            {
                var wait = Stopwatch.StartNew();
                string ready = Path.Combine(Data, "ready.id");
                while (wait.Elapsed.TotalSeconds < 18)
                {
                    if (process.HasExited) throw new InvalidOperationException("后台启动失败，Windows 返回 " + process.ExitCode + "。请检查 Windows PowerShell 和本机执行策略。");
                    try {
                        if (File.Exists(ready) && File.ReadAllText(ready) == key) {
                            File.Delete(Path.Combine(Data,"startup-error.txt")); return;
                        }
                    } catch (IOException) { }
                    Thread.Sleep(140);
                }
                AtomicWrite(TokenPath, Guid.NewGuid().ToString("N"));
                throw new TimeoutException("后台启动超时。");
            }
        }
        public static void AtLogon()
        {
            if (!File.Exists(ConfigPath)) return;
            using (ControlLock()) {
                var value = Connection.Load();
                if (value.AtLogon && !Running) StartInside(value);
            }
        }
        public static void Apply(Connection value, bool takeOver)
        {
            string next = value.Serialize();
            using (ControlLock())
            {
                string previous = File.Exists(ConfigPath) ? File.ReadAllText(ConfigPath) : null;
                bool running = Running;
                var legacy = takeOver ? LegacyMonitor.Pause() : null;
                try
                {
                    if (running) StopInside();
                    AtomicWrite(ConfigPath, next);
                    StartInside(value);
                }
                catch
                {
                    if (previous == null) File.Delete(ConfigPath); else AtomicWrite(ConfigPath, previous);
                    if (legacy != null) legacy();
                    if (running && previous != null && !Running) StartInside(Connection.Load());
                    throw;
                }
            }
        }
        public static Dictionary<string,object> Status()
        {
            return ReadStatus("status.json",120);
        }
        public static Dictionary<string,object> UuStatus() { return ReadStatus("uu-status.json",40); }
        public static void PauseUu(bool pause)
        {
            string path=Path.Combine(Data,"uu-pause.txt");
            if (pause) AtomicWrite(path, DateTimeOffset.Now.AddHours(1).ToString("o"));
            else File.Delete(path);
        }
        private static Dictionary<string,object> ReadStatus(string name, int maxAge)
        {
            string path = Path.Combine(Data, name);
            if (!Running || !File.Exists(path) || !File.Exists(TokenPath)) return null;
            var status = new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(File.ReadAllText(path));
            DateTimeOffset at;
            if (Field(status, "instanceKey") != File.ReadAllText(TokenPath) ||
                !DateTimeOffset.TryParse(Field(status, "updatedAt"), out at) || DateTimeOffset.Now - at > TimeSpan.FromSeconds(maxAge)) return null;
            return status;
        }
        public static string Field(Dictionary<string,object> value, string key)
        {
            object item;
            return value != null && value.TryGetValue(key, out item) && item != null ? Convert.ToString(item, CultureInfo.InvariantCulture) : "";
        }
        public static void Forget()
        {
            using (ControlLock())
            {
                StopInside();
                foreach (var file in new[]{"connection.json","ready.id","run.id","status.json","wifi.log","wifi.log.1","startup-error.txt","watch.lock","uu-status.json","uu-pause.txt"})
                    File.Delete(Path.Combine(Data, file));
            }
        }
    }

    internal static class LegacyMonitor
    {
        private static dynamic Find()
        {
            if (!File.Exists(Path.Combine(Worker.LegacyDir,"Watch-Wifi.ps1"))) return null;
            dynamic service = Activator.CreateInstance(Type.GetTypeFromProgID("Schedule.Service",true));
            service.Connect();
            dynamic folder = service.GetFolder(@"\");
            try
            {
                string name;
                using (var id=WindowsIdentity.GetCurrent()) name="WorkWifiFailover-"+id.User.Value;
                dynamic task=folder.GetTask(name), definition=task.Definition;
                dynamic actions=definition.Actions;
                if ((int)actions.Count != 1) return null;
                dynamic action=actions.Item(1);
                string expected=Path.Combine(Worker.LegacyDir,"Watch-Wifi.ps1");
                string args=(string)action.Arguments ?? "";
                if (!String.Equals(Path.GetFileName((string)action.Path),"powershell.exe",StringComparison.OrdinalIgnoreCase) ||
                    args.IndexOf("\""+expected+"\"",StringComparison.OrdinalIgnoreCase)<0) return null;
                return task;
            }
            catch(Exception e) { uint hr=unchecked((uint)e.HResult); if(hr==0x80070002 || hr==0x80070003) return null; throw; }
        }
        public static bool Enabled()
        {
            dynamic task=Find(); return task!=null && ((bool)task.Enabled || (int)task.State==4);
        }
        public static Action Pause()
        {
            dynamic task=Find(); if(task==null) return null;
            bool enabled=(bool)task.Enabled, running=(int)task.State==4 || (int)task.State==2;
            Action restore=delegate { task.Enabled=enabled; if(running && enabled) task.Run(null); };
            try {
                task.Enabled=false;
                if(running) task.Stop(0);
                var wait=Stopwatch.StartNew();
                while ((int)task.State==4 || (int)task.State==2) {
                    if(wait.Elapsed.TotalSeconds>12) throw new TimeoutException("旧版监控尚未退出。");
                    Thread.Sleep(200);
                }
            } catch { restore(); throw; }
            return restore;
        }
    }
}
