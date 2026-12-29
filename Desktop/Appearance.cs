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
        private static void Layer(DrawingContext dc,Brush fill,string path)
        {
            dc.DrawGeometry(fill,null,Geometry.Parse(path));
        }

        // Build once per palette. Drawing from the same bitmap in the panels
        // keeps the waves continuous when the window resizes, even on Windows 10.
        private static readonly ImageSource[] art=new ImageSource[2];
        private static readonly ImageSource[] frosted=new ImageSource[2];
        // Blur at one third resolution once, so dragging a panel or moving the mouse
        // never runs a full-window filter. Overscan keeps alpha out of the edges.
        private static ImageSource Frosted(bool dark)
        {
            int id=dark?1:0;
            if(frosted[id]!=null) return frosted[id];
            var layer=new DrawingVisual();
            using(var dc=layer.RenderOpen()) {
                var source=new ImageBrush(Wallpaper(dark)) {
                    Stretch=Stretch.Fill, TileMode=TileMode.FlipXY,
                    ViewportUnits=BrushMappingMode.Absolute,Viewport=new Rect(0,0,450,300)
                };
                dc.DrawRectangle(source,null,new Rect(-36,-36,522,372));
            }
            var blurred=new System.Windows.Controls.Border {
                Width=522,Height=372,Background=new VisualBrush(layer),
                Effect=new System.Windows.Media.Effects.BlurEffect { Radius=12 }
            };
            blurred.Measure(new Size(522,372));
            blurred.Arrange(new Rect(-36,-36,522,372));
            var dest=new System.Windows.Media.Imaging.RenderTargetBitmap(450,300,96,96,PixelFormats.Pbgra32);
            dest.Render(blurred);dest.Freeze();return frosted[id]=dest;
        }
        private static ImageSource Wallpaper(bool dark)
        {
            int id=dark?1:0;
            if(art[id]!=null) return art[id];
            var v=new DrawingVisual();
            using(var dc=v.RenderOpen()) {
                dc.DrawRectangle(dark ? Blend("#0B1833","#171638","#20183E") : Blend("#B2DCFF","#D3E4FF","#E5D4FF"),null,new Rect(0,0,1200,800));
                Glow(dc,dark?"#A70074CC":"#B979F7FF",485,-150,500,460);
                Glow(dc,dark?"#AC6F41D1":"#D08488FF",1070,18,470,500);
                Glow(dc,dark?"#ABAD499A":"#F8FFBDDF",1330,370,460,460);
                Glow(dc,dark?"#532BAADF":"#D5FBFEFF",645,445,670,560);
                Layer(dc,dark?Blend("#71323690","#AA326BF3","#0CA2D6FF"):Blend("#B96581FF","#A45A8BFF","#46F0F6FF"),
                    "M0,83 C340,251 493,692 1060,182 C748,539 524,705 0,488Z");
                Layer(dc,dark?Blend("#DB2644B1","#765288F3","#061BBFFD"):Blend("#DF6994FF","#C788A7FF","#15B1F8FF"),
                    "M0,175 C415,376 558,809 1200,8 L1200,586 L0,800Z");
                Layer(dc,dark?Blend("#244BA3FC","#6569DCFD","#03143AC6"):Blend("#2F4796FF","#C1FEFEFF","#332199FF"),
                    "M0,685 C450,730 831,505 1200,50 C769,678 565,713 0,795Z");
                Layer(dc,dark?Blend("#992C449E","#E91F1E62","#CC4B29AC"):Blend("#A397EFFF","#E48D93FF","#DCBB92FF"),
                    "M0,790 C601,724 705,663 1200,250 L1200,802 L0,802Z");
                Layer(dc,dark?Blend("#088DCCFF","#745B9DFE","#AA9B74FF"):Blend("#11569BFF","#ADEEFBFF","#D3FFEFFF"),
                    "M0,788 C685,730 777,686 1200,298 L1200,355 C773,712 531,752 0,790Z");
                Glow(dc,dark?"#86464AE5":"#B2877FFF",7,580,390,425);
                Glow(dc,dark?"#9248AAF0":"#B27FFAFF",410,875,420,320);
                Glow(dc,dark?"#6C7C38C9":"#CBF8BCFF",1160,820,530,310);
            }
            var target=new System.Windows.Media.Imaging.RenderTargetBitmap(1200,800,96,96,PixelFormats.Pbgra32);
            target.Render(v); target.Freeze(); return art[id]=target;
        }
        private static void Glow(DrawingContext dc,string color,double x,double y,double rx,double ry)
        {
            var c=ColorOf(color);var clear=Color.FromArgb(0,c.R,c.G,c.B);
            dc.DrawEllipse(new RadialGradientBrush(c,clear),null,new Point(x,y),rx,ry);
        }
        public static void Paint(Window window,string mode)
        {
            bool dark=mode=="dark" || (mode=="system" && SystemDark());
            var r=window.Resources;
            string[,] colors={
                {"Ink","#152345","#F1F6FF"},{"Muted","#485D83","#BCCAE4"},{"Accent","#235AE4","#93C1FF"},
                {"Primary","#205CDE","#3263D8"},{"Line","#246385B7","#37B0CBFF"},{"Control","#9CFBFDFF","#453F5886"},
                {"Input","#ADFAFCFF","#99121C3D"},{"Selected","#AFCDE2FF","#824267AA"},{"Badge","#EEFFFFFF","#E022335D"},
                {"OK","#007C5D","#57E5B4"},{"Idle","#9D590C","#FFCD81"},{"On","#20CD96","#20CD96"},
                {"Blue","#205EED","#7EBBFF"},{"BlueTint","#244B87FF","#363D8FFF"},
                {"Purple","#7643DE","#C2A4FF"},{"PurpleTint","#248253FF","#3F9460FF"},
                {"GreenTint","#2620B89C","#3021D6AE"},{"Teal","#008575","#58E0C6"},
                {"Danger","#B32C50","#FFA5BB"},{"Off","#6D8195B8","#8B5B729A"},
                {"Shine","#BFFFFFFF","#3EBAE0FF"},{"Clear","#00FFFFFF","#00FFFFFF"}
            };
            for(int i=0;i<colors.GetLength(0);i++) r[colors[i,0]]=Solid(colors[i,dark?2:1]);
            r["IsNight"]=dark;
            var artBrush=new ImageBrush(Wallpaper(dark)) { Stretch=Stretch.Fill }; artBrush.Freeze();
            r["Landscape"]=artBrush;
            var frost=new ImageBrush(Frosted(dark)) { Stretch=Stretch.Fill }; frost.Freeze();
            r["Frost"]=frost;
            r["Rail"]=dark?Blend("#E0152443","#BE112046","#BF1C214C"):Blend("#DAFFFFFF","#ACF1F7FF","#95EDF6FF");
            r["Bar"]=dark?Blend("#F01A274E","#DA142649","#EE241A49"):Blend("#F9FFFFFF","#D1F8FCFF","#D6FBF8FF");
            r["GlassBrush"]=dark?Blend("#E61F305A","#CD18284D","#B8211A4A"):Blend("#F3FFFFFF","#BFF8FBFF","#A6F5F6FF");
            r["Hero"]=dark?Blend("#FF0D64CE","#FF2446C6","#FF6136B9"):Blend("#FF087AE2","#FF2354DD","#FF774DE5");
            r["Brand"]=Blend("#1D9FFF","#2E63EE","#7341E0");
            r["Active"]=dark?Blend("#337EFC","#345CE9","#5E55E2"):Blend("#277BFA","#2D64F0","#524FEA");
            r["Rim"]=dark?Blend("#85A8D7FF","#165882BE","#638590FF"):Blend("#FFFFFF","#88FFFFFF","#D4FFFFFF");
            r["Glaze"]=dark?Blend("#1968C2FF","#008BD2FF","#103D80FF"):Blend("#45FFFFFF","#00FFFFFF","#25D3E6FF");
            var edge=new LinearGradientBrush {StartPoint=new Point(0,.07),EndPoint=new Point(1,.93)};
            edge.GradientStops.Add(new GradientStop(ColorOf(dark?"#478DD9FF":"#84FFFFFF"),0));
            edge.GradientStops.Add(new GradientStop(ColorOf("#00FFFFFF"),.28));
            edge.GradientStops.Add(new GradientStop(ColorOf(dark?"#1B7799F3":"#1A848DF1"),.52));
            edge.GradientStops.Add(new GradientStop(ColorOf("#00FFFFFF"),.75));
            edge.GradientStops.Add(new GradientStop(ColorOf(dark?"#44BCB3FF":"#82FBFEFF"),1));
            r["Lip"]=new Pen(edge,2.9);
            ((Pen)r["Lip"]).Freeze();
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
