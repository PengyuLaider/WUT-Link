using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Security;
using System.Security.Cryptography;
using System.Text;

namespace WorkWifi
{
    // Private to the Windows user. The portable network-profile format contains none of this record.
    public sealed class UserSecret : IDisposable
    {
        public string UserName { get; private set; }
        public SecureString Password { get; private set; }
        public void Dispose() { Password.Dispose(); }

        public static string Seal(string username, SecureString password)
        {
            byte[] name = Encoding.UTF8.GetBytes(username);
            if (name.Length == 0 || name.Length > 4096 || password.Length == 0) throw new ArgumentException("请输入校园网账号和密码。");
            byte[] data = new byte[4 + name.Length + password.Length * 2];
            IntPtr chars = IntPtr.Zero;
            try
            {
                Buffer.BlockCopy(BitConverter.GetBytes(name.Length), 0, data, 0, 4);
                Buffer.BlockCopy(name, 0, data, 4, name.Length);
                chars = Marshal.SecureStringToGlobalAllocUnicode(password);
                Marshal.Copy(chars, data, 4 + name.Length, password.Length * 2);
                return Convert.ToBase64String(ProtectedData.Protect(data, null, DataProtectionScope.CurrentUser));
            }
            finally { if (chars != IntPtr.Zero) Marshal.ZeroFreeGlobalAllocUnicode(chars); Array.Clear(data, 0, data.Length); }
        }

        public static UserSecret Open(string encoded)
        {
            byte[] data = ProtectedData.Unprotect(Convert.FromBase64String(encoded), null, DataProtectionScope.CurrentUser);
            var pass = new SecureString();
            try
            {
                if (data.Length < 7) throw new InvalidDataException("校园网凭据无效。");
                int count = BitConverter.ToInt32(data, 0);
                if (count < 1 || count > 4096 || count >= data.Length - 4 || (data.Length - count - 4) % 2 != 0)
                    throw new InvalidDataException("校园网凭据格式无效。");
                string name = Encoding.UTF8.GetString(data, 4, count);
                for (int i = count + 4; i < data.Length; i += 2) pass.AppendChar(BitConverter.ToChar(data, i));
                pass.MakeReadOnly();
                return new UserSecret { UserName = name, Password = pass };
            }
            catch { pass.Dispose(); throw; }
            finally { Array.Clear(data, 0, data.Length); }
        }
    }
}
