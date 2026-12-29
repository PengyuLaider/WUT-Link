using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Net.NetworkInformation;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Media;
using System.Windows.Media.Animation;
using System.Windows.Shell;
using System.Windows.Threading;
using WorkWifi;

namespace WutLink
{
    public sealed class RateGraph : FrameworkElement
    {
        private double[] points=new double[0];
        public static readonly DependencyProperty StrokeProperty=DependencyProperty.Register(
            "Stroke",typeof(SolidColorBrush),typeof(RateGraph),new FrameworkPropertyMetadata(Brushes.Blue,FrameworkPropertyMetadataOptions.AffectsRender));
        public SolidColorBrush Stroke { get { return (SolidColorBrush)GetValue(StrokeProperty); } set { SetValue(StrokeProperty,value); } }
        internal void Plot(double[] values) {points=values;InvalidateVisual();}
        protected override void OnRender(DrawingContext dc)
        {
            var w=ActualWidth-10;var h=ActualHeight-9;
            if(w<=1 || h<=1 || Stroke==null) return;
            var c=Stroke.Color;
            var guide=new Pen(new SolidColorBrush(Color.FromArgb(47,c.R,c.G,c.B)),1){DashStyle=DashStyles.Dash};
            dc.DrawLine(guide,new Point(2,h+2),new Point(w+6,h+2));
            if(points.Length==0) return;
            double max=Math.Max(1,points.Max());
            var line=new StreamGeometry();var fill=new StreamGeometry();
            Point last=new Point();
            using(var path=line.Open()) using(var shade=fill.Open()) {
                for(int i=0;i<points.Length;i++) {
                    var pt=new Point(w+5-(points.Length-1-i)*w/(Shell.SampleCount-1),2+h-h*points[i]/max);
                    if(i==0) {path.BeginFigure(pt,false,false);shade.BeginFigure(new Point(pt.X,h+6),true,true);shade.LineTo(pt,true,false);}
                    else {
                        double mid=(pt.X+last.X)/2;
                        var a=new Point(mid,last.Y);var b=new Point(mid,pt.Y);
                        path.BezierTo(a,b,pt,true,true);shade.BezierTo(a,b,pt,true,true);
                    }
                    last=pt;
                }
                shade.LineTo(new Point(last.X,h+6),true,false);
            }
            var gradient=new LinearGradientBrush(Color.FromArgb(89,c.R,c.G,c.B),Color.FromArgb(4,c.R,c.G,c.B),90);
            dc.DrawGeometry(gradient,null,fill);dc.DrawGeometry(null,new Pen(Stroke,2.2),line);
            dc.DrawEllipse(Stroke,new Pen(Brushes.White,1.5),last,3.7,3.7);
        }
    }

    internal sealed partial class Shell
    {
        private readonly DispatcherTimer sampleTimer=new DispatcherTimer{Interval=TimeSpan.FromSeconds(2)};
        private readonly DispatcherTimer glassTimer=new DispatcherTimer{Interval=TimeSpan.FromMilliseconds(450)};
        private bool monitorOn,sampling,folded;
        private string visibleSsid="";
        internal const int SampleCount=30;
        private readonly Queue<double> downHistory=new Queue<double>(),upHistory=new Queue<double>();
        private Counters previous;

        // Resolve the adapter from WLAN's current connection rather than the default route (often a VPN).
        private sealed class Counters
        {
            public long In,Out,Tick;
            public Guid Adapter;
            public string Ssid;
            public static Counters Read(string ssid)
            {
                if(String.IsNullOrEmpty(ssid)) return null;
                using(var wlan=new WlanClient()) {
                    var radio=wlan.GetAdapters().FirstOrDefault(a=>a.State==WlanClient.InterfaceState.Connected && a.Ssid==ssid);
                    if(radio==null) return null;
                    foreach(var card in NetworkInterface.GetAllNetworkInterfaces()) {
                        Guid id;
                        if(!Guid.TryParse(card.Id,out id) || id!=radio.Id || card.OperationalStatus!=OperationalStatus.Up) continue;
                        var stats=card.GetIPStatistics();
                        return new Counters { In=stats.BytesReceived,Out=stats.BytesSent,Adapter=id,Ssid=ssid,Tick=Stopwatch.GetTimestamp() };
                    }
                }
                return null;
            }
        }
        private static string FormatSpeed(double bytes,out string unit)
        {
            int scale=0;
            while(bytes>=1024 && scale<3){bytes/=1024;scale++;}
            unit=new[]{"B/s","KB/s","MB/s","GB/s"}[scale];
            return bytes.ToString(scale==0 || bytes>=100 ? "0" : "0.00",CultureInfo.InvariantCulture);
        }
        private void PlotRates(string prefix,Queue<double> series)
        {
            var label=T(prefix+"Value");var units=T(prefix+"Unit");var peak=T(prefix+"Peak");
            if(series.Count==0){label.Text="—";units.Text="";peak.Text=visibleSsid==""?"未连接":"等待采样";}
            else {
                string unit;
                label.Text=FormatSpeed(series.Last(),out unit); units.Text=unit;
                peak.Text="峰值  "+FormatSpeed(series.Max(),out unit)+" "+unit;
            }
            Get<RateGraph>(prefix+"Chart").Plot(series.ToArray());
        }
        private void ResetRates()
        {
            previous=null;downHistory.Clear();upHistory.Clear();
            PlotRates("Down",downHistory);PlotRates("Up",upHistory);
        }
        public void AddRates(double down,double up)
        {
            downHistory.Enqueue(down);upHistory.Enqueue(up);
            if(downHistory.Count>SampleCount) {downHistory.Dequeue();upHistory.Dequeue();}
            PlotRates("Down",downHistory);PlotRates("Up",upHistory);
        }
        private async Task Sample()
        {
            if(!live || sampling || closed || !View.IsVisible || current!=0 || View.WindowState==WindowState.Minimized) return;
            string network=visibleSsid; if(network=="") return;
            sampling=true;
            try {
                var now=await Task.Run(()=>Counters.Read(network));
                if(closed || current!=0 || network!=visibleSsid) return;
                if(now==null) { ResetRates();T("UpPeak").Text=T("DownPeak").Text="暂不可用";return; }
                var old=previous;
                double elapsed=old==null?0:(now.Tick-old.Tick)/(double)Stopwatch.Frequency;
                if(old==null || old.Adapter!=now.Adapter || old.Ssid!=network || elapsed<=0 || elapsed>7 || now.In<old.In || now.Out<old.Out)
                    ResetRates();
                else AddRates((now.In-old.In)/elapsed,(now.Out-old.Out)/elapsed);
                previous=now;
            } catch(Exception) {
                if(!closed){ResetRates();T("UpPeak").Text=T("DownPeak").Text="暂不可用";}
            } finally {sampling=false;}
        }
        private void Mirror(string primary,string quick)
        {
            var a=C(primary);var b=C(quick);
            b.IsChecked=a.IsChecked;
            RoutedEventHandler sync=(s,e)=>{
                if(a.IsChecked==b.IsChecked) return;
                if(s==a) b.IsChecked=a.IsChecked;else a.IsChecked=b.IsChecked;
                Note("设置已修改，点击“保存并启动”后生效。");
            };
            a.Checked+=sync;a.Unchecked+=sync;b.Checked+=sync;b.Unchecked+=sync;
        }
        private void UpdateMode()
        {
            R(C("Recovery").IsChecked==true?"AutoMode":"ObserveMode").IsChecked=true;
        }
        private void UpdateRail(double width)
        {
            bool mini=folded || width<945;
            Get<ColumnDefinition>("RailColumn").Width=new GridLength(mini?76:194);
            View.Resources["RailText"]=mini?Visibility.Collapsed:Visibility.Visible;
            View.Resources["WideOnly"]=width<945?Visibility.Collapsed:Visibility.Visible;
            View.Resources["SideInset"]=new Thickness(mini?0:14,0,0,0);
            View.Resources["RailAlign"]=mini?HorizontalAlignment.Center:HorizontalAlignment.Left;
            View.Resources["QuickPadding"]=width<820?new Thickness(9,8,9,8):new Thickness(17,10,17,10);
            B("Fold").Visibility=width<945?Visibility.Collapsed:Visibility.Visible;
            B("Fold").ToolTip=mini?"展开侧栏":"收起侧栏";
            var row=Get<Grid>("Metrics");
            bool narrow=width<865;
            Grid.SetColumnSpan(Get<GlassSurface>("NetworkHero"),narrow?3:1);
            Grid.SetRow(Get<Grid>("Transfer"),narrow?1:0);
            Grid.SetColumn(Get<Grid>("Transfer"),narrow?0:2);
            Grid.SetColumnSpan(Get<Grid>("Transfer"),narrow?3:1);
            Get<Grid>("Transfer").Margin=new Thickness(0,narrow?14:0,0,0);
            row.MinHeight=narrow?365:206;
        }
        private void PaintWindow()
        {
            Appearance.Paint(View,theme);
            bool night=(bool)View.Resources["IsNight"];
            View.Resources["QuickGlyph"]=View.Resources[night?"SunIcon":"MoonIcon"];
            B("ThemeQuick").ToolTip=night?"切换到浅色":"切换到深色";
        }
        private void SaveGlass()
        {
            if(!live || !glassTimer.IsEnabled) return;
            glassTimer.Stop();
            try { Worker.AtomicWrite(Path.Combine(Worker.Data,"glass.txt"),T("ClarityPercent").Text.TrimEnd('%')); }
            catch(Exception ex){ if(!closed) Note(ex.GetBaseException().Message); }
        }
        private void ChangeClarity()
        {
            double value=Math.Round(Get<Slider>("Clarity").Value);
            GlassSurface.SetClarity(Get<Grid>("Surface"),value);
            T("ClarityPercent").Text=value.ToString(CultureInfo.InvariantCulture)+"%";
        }
        private void SetupDashboard()
        {
            var surface=Get<Grid>("Surface");
            if(live) {
                var work=SystemParameters.WorkArea;
                View.Width=Math.Min(View.Width,Math.Max(View.MinWidth,work.Width-24));
                View.Height=Math.Min(View.Height,Math.Max(View.MinHeight,work.Height-16));
            }
            var chrome=new WindowChrome{CaptionHeight=59,CornerRadius=new CornerRadius(0),
                ResizeBorderThickness=new Thickness(6),GlassFrameThickness=new Thickness(0),UseAeroCaptionButtons=false};
            WindowChrome.SetWindowChrome(View,chrome);
            foreach(string part in new[]{"NavPlate","HeaderTools","Fold"}) WindowChrome.SetIsHitTestVisibleInChrome(Get<FrameworkElement>(part),true);
            B("Minimize").Click+=(s,e)=>SystemCommands.MinimizeWindow(View);
            B("Maximize").Click+=(s,e)=>{ if(View.WindowState==WindowState.Maximized) SystemCommands.RestoreWindow(View);else SystemCommands.MaximizeWindow(View); };
            View.StateChanged+=(s,e)=>{
                bool max=View.WindowState==WindowState.Maximized;
                surface.Margin=max?SystemParameters.WindowResizeBorderThickness:new Thickness(0);
                B("Maximize").ToolTip=max?"还原":"最大化";
                if(View.WindowState==WindowState.Minimized) ResetRates();
            };
            B("Close").Click+=(s,e)=>View.Close();
            B("Fold").Click+=(s,e)=>{ folded=!folded;UpdateRail(surface.ActualWidth); };
            surface.SizeChanged+=(s,e)=>{ if(e.WidthChanged) UpdateRail(e.NewSize.Width); };
            UpdateRail(View.Width);
            B("GoBackup").Click+=(s,e)=>Navigate(2);
            Mirror("AutoLogin","QuickLogin"); Mirror("KeepUuRemote","QuickUu");
            UpdateMode();
            C("Recovery").Checked+=(s,e)=>UpdateMode(); C("Recovery").Unchecked+=(s,e)=>UpdateMode();
            R("AutoMode").Checked+=(s,e)=>{ C("Recovery").IsChecked=true; Note("保存后，监控会按设置自动认证和切换网络。"); };
            R("ObserveMode").Checked+=(s,e)=>{ C("Recovery").IsChecked=false; Note("保存后，只观察网络状态，不自动认证或切换 Wi-Fi。"); };
            var slider=Get<Slider>("Clarity");
            if(live) {
                try {
                    string path=Path.Combine(Worker.Data,"glass.txt");int value;
                    if(File.Exists(path) && Int32.TryParse(File.ReadAllText(path),out value)) slider.Value=value;
                } catch(IOException){} catch(UnauthorizedAccessException){}
            }
            ChangeClarity();
            slider.ValueChanged+=(s,e)=>{ ChangeClarity(); if(live){glassTimer.Stop();glassTimer.Start();} };
            glassTimer.Tick+=(s,e)=>SaveGlass();
            sampleTimer.Tick+=async(s,e)=>await Sample();
            View.Loaded+=(s,e)=>{ if(live) sampleTimer.Start(); };
            View.Closed+=(s,e)=>{sampleTimer.Stop();SaveGlass();};
            ResetRates();
        }
        private void ShowHome(bool running,string ssid,string code,string automatic)
        {
            monitorOn=running;
            if(visibleSsid!=ssid){visibleSsid=ssid;ResetRates();}
            var power=B("StopMonitor");
            power.ToolTip=running?"停止本次监控和 UU 自动恢复，保留 Wi-Fi 连接":"保存设置并启动监控";
            AutomationProperties.SetName(power,running?"停止本次监控":"保存并启动监控");
            T("PowerLabel").Text=running?"停止监控":"启动监控";
            T("RailStatus").Text=running?"监控运行中":"监控未启动";
            Get<System.Windows.Shapes.Ellipse>("RailDot").SetResourceReference(System.Windows.Shapes.Shape.FillProperty,running?"On":"Idle");
            T("HomeMode").Text=!running?"已停止":(automatic==""?saved.Recover:automatic!="False")?"自动恢复":"只观察";
            T("InternetAccess").SetResourceReference(TextBlock.ForegroundProperty,code=="Online"?"OK":"Ink");
            T("HomeCampus").Text=E("CampusName").Text;
            T("HomeBackup").Text=List.Items.Count==0?"未添加":List.Items.Count+" 个网络";
            if(live) {
                string detailText=!saved.KeepUuRemote?"未启用":"未启动";
                if(saved.KeepUuRemote && running) {
                    try { detailText=UuMonitor.PauseUntil(Worker.Data)>DateTimeOffset.Now?"已暂停":RemoteLabel(Worker.Field(Worker.UuStatus(),"state")); }
                    catch(Exception) {detailText="等待更新";}
                }
                T("HomeRemote").Text=detailText;
            }
        }
        private void Transition(int index)
        {
            if(index==0) { T("HomeCampus").Text=E("CampusName").Text; T("HomeBackup").Text=List.Items.Count==0?"未添加":List.Items.Count+" 个网络"; }
            if(!live || !View.IsLoaded) return;
            if(index==0) BeginHomeRefresh();
            if(!SystemParameters.ClientAreaAnimation || SystemParameters.HighContrast) return;
            var page=Get<StackPanel>(sections[index]);
            var slide=new TranslateTransform();page.RenderTransform=slide;
            var ease=new CubicEase{EasingMode=EasingMode.EaseOut};
            var duration=new Duration(TimeSpan.FromMilliseconds(205));
            slide.BeginAnimation(TranslateTransform.YProperty,new DoubleAnimation(9,0,duration){EasingFunction=ease,FillBehavior=FillBehavior.Stop});
            page.BeginAnimation(UIElement.OpacityProperty,new DoubleAnimation(.55,1,duration){EasingFunction=ease,FillBehavior=FillBehavior.Stop});
        }
        private async void BeginHomeRefresh(){await Refresh();await Sample();}
    }
}
