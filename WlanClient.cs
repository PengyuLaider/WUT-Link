using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Runtime.InteropServices;
using System.Text;

namespace WorkWifi
{
    public sealed class WlanClient : IDisposable
    {
        private const int CurrentConnectionOpcode = 7;
        private const int ProfileConnectionMode = 0;
        private const int InfrastructureBss = 1;
        private const uint ErrorInvalidState = 5023;
        private const int ListHeaderSize = 8;
        private const int MaxNameLength = 256;
        private const int MaxSsidLength = 32;
        private IntPtr handle;

        public enum InterfaceState
        {
            NotReady, Connected, AdHoc, Disconnecting, Disconnected,
            Associating, Discovering, Authenticating
        }

        public sealed class Adapter
        {
            public Guid Id { get; internal set; }
            public InterfaceState State { get; internal set; }
            public string Ssid { get; internal set; }
        }

        public sealed class Network
        {
            public string Ssid { get; internal set; }
            public string ProfileName { get; internal set; }
            public uint SignalQuality { get; internal set; }
        }

        [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
        private struct InterfaceInfo
        {
            public Guid Id;
            [MarshalAs(UnmanagedType.ByValTStr, SizeConst = MaxNameLength)]
            public string Description;
            public InterfaceState State;
        }

        [StructLayout(LayoutKind.Sequential)]
        private struct Dot11Ssid
        {
            public uint Length;
            [MarshalAs(UnmanagedType.ByValArray, SizeConst = MaxSsidLength)]
            public byte[] Bytes;

            public string Decode()
            {
                return Encoding.UTF8.GetString(Bytes, 0, (int)Math.Min(Length, MaxSsidLength));
            }
        }

        // The SSID is the first field of wlanAssociationAttributes.
        [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
        private struct ConnectionAttributesPrefix
        {
            public InterfaceState State;
            public int Mode;
            [MarshalAs(UnmanagedType.ByValTStr, SizeConst = MaxNameLength)]
            public string ProfileName;
            public Dot11Ssid Ssid;
        }

        [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
        private struct AvailableNetwork
        {
            [MarshalAs(UnmanagedType.ByValTStr, SizeConst = MaxNameLength)]
            public string ProfileName;
            public Dot11Ssid Ssid;
            public int BssType;
            public uint BssidCount;
            public int Connectable;
            public uint NotConnectableReason;
            public uint PhyTypeCount;
            [MarshalAs(UnmanagedType.ByValArray, SizeConst = 8)]
            public int[] PhyTypes;
            public int MorePhyTypes;
            public uint SignalQuality;
            public int SecurityEnabled;
            public int AuthAlgorithm;
            public int CipherAlgorithm;
            public uint Flags;
            public uint Reserved;
        }

        [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
        private struct ConnectionParameters
        {
            public int Mode;
            [MarshalAs(UnmanagedType.LPWStr)]
            public string ProfileName;
            public IntPtr Ssid;
            public IntPtr DesiredBssidList;
            public int BssType;
            public uint Flags;
        }

        [DllImport("wlanapi.dll")]
        private static extern uint WlanOpenHandle(uint version, IntPtr reserved, out uint negotiated, out IntPtr client);
        [DllImport("wlanapi.dll")]
        private static extern uint WlanCloseHandle(IntPtr client, IntPtr reserved);
        [DllImport("wlanapi.dll")]
        private static extern uint WlanEnumInterfaces(IntPtr client, IntPtr reserved, out IntPtr list);
        [DllImport("wlanapi.dll")]
        private static extern uint WlanQueryInterface(IntPtr client, ref Guid id, int opcode, IntPtr reserved,
            out uint size, out IntPtr data, IntPtr valueType);
        [DllImport("wlanapi.dll")]
        private static extern uint WlanGetAvailableNetworkList(IntPtr client, ref Guid id, uint flags,
            IntPtr reserved, out IntPtr list);
        [DllImport("wlanapi.dll")]
        private static extern uint WlanScan(IntPtr client, ref Guid id, IntPtr ssid, IntPtr ies, IntPtr reserved);
        [DllImport("wlanapi.dll")]
        private static extern uint WlanConnect(IntPtr client, ref Guid id, ref ConnectionParameters parameters, IntPtr reserved);
        [DllImport("wlanapi.dll")]
        private static extern void WlanFreeMemory(IntPtr memory);

        public WlanClient()
        {
            uint version;
            Check(WlanOpenHandle(2, IntPtr.Zero, out version, out handle), "WlanOpenHandle");
        }

        public Adapter[] GetAdapters()
        {
            IntPtr list;
            Check(WlanEnumInterfaces(handle, IntPtr.Zero, out list), "WlanEnumInterfaces");
            try
            {
                var adapters = new List<Adapter>();
                int count = Marshal.ReadInt32(list);
                int size = Marshal.SizeOf(typeof(InterfaceInfo));
                for (int index = 0; index < count; index++)
                {
                    IntPtr entry = IntPtr.Add(list, ListHeaderSize + index * size);
                    var info = (InterfaceInfo)Marshal.PtrToStructure(entry, typeof(InterfaceInfo));
                    var adapter = new Adapter { Id = info.Id, State = info.State };
                    if (adapter.State == InterfaceState.Connected)
                        adapter.Ssid = GetConnectedSsid(adapter.Id);
                    adapters.Add(adapter);
                }
                return adapters.ToArray();
            }
            finally { WlanFreeMemory(list); }
        }

        private string GetConnectedSsid(Guid adapterId)
        {
            uint size;
            IntPtr data;
            uint result = WlanQueryInterface(handle, ref adapterId, CurrentConnectionOpcode, IntPtr.Zero,
                out size, out data, IntPtr.Zero);
            if (result == ErrorInvalidState) return null;
            Check(result, "WlanQueryInterface");
            try
            {
                var connection = (ConnectionAttributesPrefix)Marshal.PtrToStructure(data, typeof(ConnectionAttributesPrefix));
                return connection.State == InterfaceState.Connected ? connection.Ssid.Decode() : null;
            }
            finally { WlanFreeMemory(data); }
        }

        public Network[] GetAvailableNetworks(Guid adapterId)
        {
            IntPtr list;
            Check(WlanGetAvailableNetworkList(handle, ref adapterId, 0, IntPtr.Zero, out list),
                "WlanGetAvailableNetworkList");
            try
            {
                var networks = new List<Network>();
                int count = Marshal.ReadInt32(list);
                int size = Marshal.SizeOf(typeof(AvailableNetwork));
                for (int index = 0; index < count; index++)
                {
                    IntPtr entry = IntPtr.Add(list, ListHeaderSize + index * size);
                    var network = (AvailableNetwork)Marshal.PtrToStructure(entry, typeof(AvailableNetwork));
                    if (network.Connectable != 0 && network.BssType == InfrastructureBss &&
                        network.Ssid.Length != 0 && !String.IsNullOrEmpty(network.ProfileName))
                    {
                        networks.Add(new Network { Ssid = network.Ssid.Decode(), ProfileName = network.ProfileName,
                            SignalQuality = network.SignalQuality });
                    }
                }
                return networks.ToArray();
            }
            finally { WlanFreeMemory(list); }
        }

        public void Scan(Guid adapterId)
        {
            Check(WlanScan(handle, ref adapterId, IntPtr.Zero, IntPtr.Zero, IntPtr.Zero), "WlanScan");
        }

        public void Connect(Guid adapterId, Network network)
        {
            byte[] bytes = Encoding.UTF8.GetBytes(network.Ssid);
            var ssid = new Dot11Ssid { Length = (uint)bytes.Length, Bytes = new byte[MaxSsidLength] };
            Array.Copy(bytes, ssid.Bytes, bytes.Length);
            IntPtr ssidPointer = Marshal.AllocHGlobal(Marshal.SizeOf(typeof(Dot11Ssid)));
            try
            {
                Marshal.StructureToPtr(ssid, ssidPointer, false);
                var parameters = new ConnectionParameters { Mode = ProfileConnectionMode, ProfileName = network.ProfileName,
                    Ssid = ssidPointer, BssType = InfrastructureBss };
                Check(WlanConnect(handle, ref adapterId, ref parameters, IntPtr.Zero), "WlanConnect");
            }
            finally { Marshal.FreeHGlobal(ssidPointer); }
        }

        public void Dispose()
        {
            if (handle == IntPtr.Zero) return;
            WlanCloseHandle(handle, IntPtr.Zero);
            handle = IntPtr.Zero;
        }

        private static void Check(uint result, string operation)
        {
            if (result == 0) return;
            int code = unchecked((int)result);
            string message = new Win32Exception(code).Message;
            throw new Win32Exception(code, String.Format("{0} failed (0x{1:X8}). {2}", operation, result, message));
        }
    }
}
