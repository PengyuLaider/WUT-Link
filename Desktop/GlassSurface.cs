using System;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Input;

namespace WutLink
{
    public sealed class GlassSurface : Border
    {
        public static readonly DependencyProperty ClarityProperty=DependencyProperty.RegisterAttached(
            "Clarity",typeof(double),typeof(GlassSurface),
            new FrameworkPropertyMetadata(55.0,FrameworkPropertyMetadataOptions.Inherits|FrameworkPropertyMetadataOptions.AffectsRender));
        public static void SetClarity(DependencyObject element,double value){element.SetValue(ClarityProperty,value);}
        public static double GetClarity(DependencyObject element){return (double)element.GetValue(ClarityProperty);}
        private Point? shine;
        private static readonly Brush glint=MakeGlint();
        private static Brush MakeGlint()
        {
            var b=new RadialGradientBrush(Color.FromArgb(38,238,251,255),Color.FromArgb(0,224,242,255));
            b.Freeze();return b;
        }
        protected override void OnMouseMove(MouseEventArgs e)
        {
            base.OnMouseMove(e);
            if(!SystemParameters.ClientAreaAnimation || SystemParameters.HighContrast) return;
            var p=e.GetPosition(this);
            if(shine==null || (p-shine.Value).LengthSquared>36) {shine=p;InvalidateVisual();}
        }
        protected override void OnMouseLeave(MouseEventArgs e)
        {
            base.OnMouseLeave(e);shine=null;InvalidateVisual();
        }

        private UIElement surface;
        private Rect drawnRegion=Rect.Empty, pending=Rect.Empty;
        public GlassSurface()
        {
            // During first arrange, the window has not yet committed its size.
            // Refresh after layout, and only if a scroll or resize changed the slice.
            LayoutUpdated+=(s,e)=>{
                if(surface!=null && Visibility==Visibility.Visible && !Object.Equals(Tag,"Hero") &&
                   ActualWidth>=8 && ActualHeight>=8 && surface.IsAncestorOf(this)) {
                    var region=Slice();
                    if(drawnRegion!=region && pending!=region){pending=region;InvalidateVisual();}
                }
            };
        }
        private Rect Slice()
        {
            double sw=surface.RenderSize.Width,sh=surface.RenderSize.Height;
            if(sw<=1 || sh<=1) return Rect.Empty;
            Point p=TranslatePoint(new Point(),surface);
            return new Rect((p.X+ActualWidth*.055)/sw,(p.Y+ActualHeight*.055)/sh,ActualWidth*.89/sw,ActualHeight*.89/sh);
        }
        protected override void OnVisualParentChanged(DependencyObject oldParent)
        {
            base.OnVisualParentChanged(oldParent);surface=null;
        }
        protected override void OnRender(DrawingContext dc)
        {
            double w=ActualWidth,h=ActualHeight,radius=CornerRadius.TopLeft;
            if(w<8 || h<8) return;
            if(surface==null) {
                var root=VisualTreeHelper.GetParent(this) as FrameworkElement;
                while(root!=null && root.Name!="Surface") root=VisualTreeHelper.GetParent(root) as FrameworkElement;
                surface=root;
            }
            var rect=new Rect(.7,.7,w-1.4,h-1.4);
            bool hero=Object.Equals(Tag,"Hero"), dark=TrueResource("IsNight");
            for(int i=5;i>=1;i--) {
                var tone=Color.FromArgb((byte)(dark ? 7 : 4),8,30,92);
                dc.DrawRoundedRectangle(new SolidColorBrush(tone),null,new Rect(1-i*.9,2+i*.5,w-2+i*1.8,h-2+i*.9),radius+i,radius+i);
            }
            // Refract a slightly magnified slice of the application's own wallpaper.
            // Never capture the desktop, other applications or the user's credentials.
            var wall=TryFindResource("Frost") as ImageBrush;
            drawnRegion=surface==null || hero?Rect.Empty:Slice();
            pending=Rect.Empty;
            if(wall!=null && !drawnRegion.IsEmpty) {
                var slice=wall.Clone();
                slice.ViewboxUnits=BrushMappingMode.RelativeToBoundingBox;
                slice.Viewbox=drawnRegion;
                dc.DrawRoundedRectangle(slice,null,rect,radius,radius);
                double clarity=SystemParameters.HighContrast?0:GetClarity(this);
                if(clarity<55) {
                    dc.PushOpacity(1-clarity/55);
                    dc.DrawRoundedRectangle(dark?new SolidColorBrush(Color.FromRgb(21,34,65)):Brushes.White,null,rect,radius,radius);
                    dc.Pop();
                }
                if(clarity>55) dc.PushOpacity(1-(clarity-55)/140);
                dc.DrawRoundedRectangle(Background,null,rect,radius,radius);
                if(clarity>55) dc.Pop();
            } else dc.DrawRoundedRectangle(Background,null,rect,radius,radius);
            dc.DrawRoundedRectangle(TryFindResource("Glaze") as Brush,null,rect,radius,radius);
            if(shine.HasValue) {
                dc.PushClip(new RectangleGeometry(rect,radius,radius));
                dc.DrawEllipse(glint,null,shine.Value,130,115);dc.Pop();
            }
            if(BorderBrush!=null) dc.DrawRoundedRectangle(null,new Pen(BorderBrush,1.35),rect,radius,radius);
            dc.DrawRoundedRectangle(null,TryFindResource("Lip") as Pen,new Rect(2.8,2.8,w-5.6,h-5.6),radius-2,radius-2);
        }
        private bool TrueResource(string key) {return Object.Equals(TryFindResource(key),true);}
    }
}
