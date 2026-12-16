using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Web.Script.Serialization;

namespace CampusWifi
{
    internal sealed class WifiProfile
    {
        public string Campus = "WHUT-WLAN";
        public bool AutoLogin = true;
        public int WaitSeconds = 120;
        public List<string> Backups = new List<string>();
        public string BackupGroup = "Backup";
        public bool SignalFirst;
        public bool OtherSaved;

        public string NetworkTypeLabel(string ssid, IDictionary<string, object> status)
        {
            if (String.IsNullOrEmpty(ssid)) return "—";
            object scope, group;
            if (status != null && status.TryGetValue("networkScope", out scope))
            {
                if (Equals(scope, "intranet")) return "校园内网";
                if (Equals(scope, "external")) return "外网";
            }
            // Earlier monitors already reported the campus group in their status.
            if (status != null && status.TryGetValue("networkGroup", out group))
                return Equals(group, "WHUT") ? "校园内网" : "外网";
            return ssid == Campus ? "校园内网" : "外网";
        }

        public string WorkLabel(string ssid, IDictionary<string, object> status)
        {
            if (String.IsNullOrEmpty(ssid)) return "—";
            object work;
            bool isWork = status != null && status.TryGetValue("workMode", out work) && work is bool
                ? (bool)work : (ssid == Campus || Backups.Contains(ssid));
            return isWork ? "工作网络" : "普通网络";
        }

        public static string InternetLabel(string ssid, IDictionary<string, object> status)
        {
            if (String.IsNullOrEmpty(ssid)) return "—";
            object online;
            if (status == null || !status.TryGetValue("internetOnline", out online) || !(online is bool))
                return "未检测";
            return (bool)online ? "可上网" : "暂不可用";
        }

        public static void CheckSsid(string ssid)
        {
            if (String.IsNullOrWhiteSpace(ssid) || ssid.Any(c => c < 32 || c == 127) ||
                new UTF8Encoding(false, true).GetByteCount(ssid) > 32)
                throw new InvalidDataException("Wi-Fi 名称不能为空，最长为 32 个 UTF-8 字节。");
        }

        public void Validate()
        {
            CheckSsid(Campus);
            if (WaitSeconds < 30 || WaitSeconds > 300)
                throw new InvalidDataException("认证等待时间应在 30 至 300 秒之间。");
            if (String.IsNullOrWhiteSpace(BackupGroup) || String.Equals(BackupGroup, "WHUT", StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException("备用网络组名无效。");
            var seen = new HashSet<string>(StringComparer.Ordinal);
            seen.Add(Campus);
            foreach (var name in Backups)
            {
                CheckSsid(name);
                if (!seen.Add(name)) throw new InvalidDataException("校园网和备用列表中有重复的 Wi-Fi 名称。");
            }
        }

        public string ToJson()
        {
            Validate();
            var fields = new Dictionary<string, object> {
                { "version", 1 }, { "campusSsid", Campus }, { "autoLogin", AutoLogin },
                { "loginWaitSeconds", WaitSeconds }, { "backupSsids", Backups.ToArray() },
                { "backupOrder", SignalFirst ? "signal" : "list" }, { "backupGroup", BackupGroup },
                { "tryOtherSaved", OtherSaved }
            };
            return new JavaScriptSerializer().Serialize(fields);
        }

        private static T ReadField<T>(IDictionary<string, object> fields, string key, T fallback)
        {
            object value;
            if (!fields.TryGetValue(key, out value)) return fallback;
            if (!(value is T)) throw new InvalidDataException("配置字段格式有误：" + key);
            return (T)value;
        }

        public static WifiProfile Load(string path)
        {
            if (new FileInfo(path).Length > 256 * 1024) throw new InvalidDataException("配置文件超过 256 KB。");
            return FromJson(File.ReadAllText(path));
        }

        public static WifiProfile FromJson(string json)
        {
            var fields = new JavaScriptSerializer().DeserializeObject(json) as IDictionary<string, object>;
            if (fields == null || ReadField(fields, "version", 1) != 1)
                throw new InvalidDataException("无法读取此版本的校园网配置。");
            var names = ReadField<object[]>(fields, "backupSsids", null);
            if (names == null || names.Any(v => !(v is string)))
                throw new InvalidDataException("配置文件需要包含备用 Wi-Fi 名称列表。");
            var order = ReadField(fields, "backupOrder", "signal");
            if (order != "list" && order != "signal") throw new InvalidDataException("备用网络排序方式无效。");
            var profile = new WifiProfile {
                Campus = ReadField(fields, "campusSsid", "WHUT-WLAN"),
                AutoLogin = ReadField(fields, "autoLogin", true),
                WaitSeconds = ReadField(fields, "loginWaitSeconds", 120),
                Backups = names.Cast<string>().Where(s => s.Length > 0).Distinct(StringComparer.Ordinal).ToList(),
                BackupGroup = ReadField(fields, "backupGroup", "Backup"),
                SignalFirst = order == "signal", OtherSaved = ReadField(fields, "tryOtherSaved", false)
            };
            profile.Validate();
            return profile;
        }
    }
}
