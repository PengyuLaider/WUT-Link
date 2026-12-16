using System;
using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Interop;
using System.Windows.Media;
using Microsoft.Win32;

namespace WutLink
{
    internal static class Appearance
    {
        private static Color ColorOf(string hex) { return (Color)ColorConverter.ConvertFromString(hex); }
        private static Brush Solid(string s) { var b = new SolidColorBrush(ColorOf(s)); b.Freeze(); return b; }
        private static Brush Blend(string a,string b,string c)
        {
            var gradient = new LinearGradientBrush { StartPoint=new Point(0,0), EndPoint=new Point(1,1) };
            gradient.GradientStops.Add(new GradientStop(ColorOf(a),0));
            gradient.GradientStops.Add(new GradientStop(ColorOf(b),0.55));
            gradient.GradientStops.Add(new GradientStop(ColorOf(c),1)); gradient.Freeze(); return gradient;
        }
        public static bool SystemDark()
        {
            try { return Convert.ToInt32(Registry.GetValue(@"HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize","AppsUseLightTheme",1))==0; }
            catch { return false; }
        }
        public static void Paint(Window window,string mode)
        {
            bool dark=mode=="dark" || (mode=="system" && SystemDark());
            var r=window.Resources;
            string[,] colors={
                {"Ink","#132D49","#EDF5FE"},{"Muted","#466079","#B9CEE2"},{"Accent","#09568D","#83D7FF"},
                {"Primary","#155F96","#23659B"},{"Line","#859FC0D8","#58718BA8"},{"Control","#ABFFFFFF","#AA243C56"},
                {"Input","#D9F8FCFF","#E21A2C43"},{"Selected","#D6D3EAF8","#C32B526F"},{"Badge","#BCF9FDFF","#BC193C54"},
                {"Bank","#3762A8BB","#48284B69"},{"Wave","#60EFFBFF","#3252819E"},{"Sun","#C9FFBD74","#DCFAC081"},
                {"SailRim","#E9F5FCFF","#C8BBE2EB"},{"Hull","#226089","#9DBFDB"},{"SeaLine","#785183A2","#877EB1CE"},
                {"OK","#14765E","#6DDFC4"},{"Idle","#A76C14","#FFBF69"}
            };
            for(int i=0;i<colors.GetLength(0);i++) r[colors[i,0]]=Solid(colors[i,dark?2:1]);
            r["Landscape"]=dark?Blend("#F617253F","#EC1B3952","#F1263447"):Blend("#EDDAEDFB","#EFE9F3F6","#F0C5DCE3");
            r["Mist"]=dark?Blend("#00183149","#432C6881","#00638697"):Blend("#00FFDEAD","#65FFE0A8","#00F7FBFF");
            r["Rail"]=dark?Blend("#DD263B56","#A91C3047","#CA203952"):Blend("#DFFFFFFF","#ACF1F9FF","#AFD9EFF6");
            r["GlassBrush"]=dark?Blend("#CC30465E","#A324384F","#BC263A4D"):Blend("#F5FFFFFF","#C7F8FDFF","#AFF0F8FC");
            r["Hero"]=dark?Blend("#EF233F5C","#DA2B5771","#C6556171"):Blend("#F4ECF9FF","#DFBDE6F0","#C9DFE8DD");
            r["Bar"]=dark?Blend("#E832455C","#EB263C53","#F1294054"):Blend("#F9FFFFFF","#E5EDF9FD","#F3F6FCFC");
            r["Rim"]=dark?Blend("#BC8398AD","#51455B70","#91778DA4"):Blend("#FFFFFFFF","#A9FFFFFF","#BFA0BACB");
            var glaze=new LinearGradientBrush {StartPoint=new Point(0,0),EndPoint=new Point(.12,1)};
            glaze.GradientStops.Add(new GradientStop(ColorOf(dark?"#145FC7ED":"#60FFFFFF"),0));
            glaze.GradientStops.Add(new GradientStop(ColorOf(dark?"#005FC7ED":"#00FFFFFF"),.30));
            glaze.GradientStops.Add(new GradientStop(ColorOf(dark?"#004486A3":"#004F97AD"),.85));
            glaze.GradientStops.Add(new GradientStop(ColorOf(dark?"#104486A3":"#0F4F97AD"),1));
            glaze.Freeze(); r["Glaze"]=glaze;
            var lip=new Pen(dark?Blend("#779DD5EB","#005D91A7","#344889A4"):Blend("#EEFFFFFF","#00FFFFFF","#527FAEBA"),.85);
            lip.Freeze();r["Lip"]=lip;
            r["Brand"]=Blend("#18598F","#277FA2","#D99A5D");
            r["FrontSail"]=dark?Blend("#DCF6FE","#9BCCDF","#559AB6"):Blend("#FFFFFF","#E0F6FC","#8DBFD1");
            r["BackSail"]=dark?Blend("#8BD0E8","#4486AD","#335B80"):Blend("#56A6C3","#398CB2","#225883");
            r["FarSail"]=dark?Blend("#FFD9A0","#EEAF76","#9F715E"):Blend("#FFE6AC","#ECA871","#BB7453");
            var hwnd=new WindowInteropHelper(window).Handle;
            if(hwnd==IntPtr.Zero) return;
            try {
                int appearance=dark?1:0, backdrop=3;
                DwmSetWindowAttribute(hwnd,20,ref appearance,4);
                if (DwmSetWindowAttribute(hwnd,38,ref backdrop,4)==0) {
                    var margins=new Margins{Left=-1,Right=-1,Top=-1,Bottom=-1};
                    DwmExtendFrameIntoClientArea(hwnd,ref margins);
                    var source=HwndSource.FromHwnd(hwnd); if(source!=null) source.CompositionTarget.BackgroundColor=Colors.Transparent;
                }
            } catch (DllNotFoundException) { } catch (EntryPointNotFoundException) { }
        }
        [StructLayout(LayoutKind.Sequential)] private struct Margins { public int Left,Right,Top,Bottom; }
        [DllImport("dwmapi.dll")] private static extern int DwmSetWindowAttribute(IntPtr window,int attribute,ref int value,int length);
        [DllImport("dwmapi.dll")] private static extern int DwmExtendFrameIntoClientArea(IntPtr window,ref Margins margins);
    }
}
