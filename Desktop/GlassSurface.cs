using System;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;

namespace WutLink
{
    public sealed class GlassSurface : Border
    {
        private Point? highlight;
        protected override void OnMouseMove(MouseEventArgs e)
        {
            base.OnMouseMove(e);
            if (!SystemParameters.ClientAreaAnimation || SystemParameters.HighContrast) return;
            var p=e.GetPosition(this);
            if (!highlight.HasValue || (p-highlight.Value).LengthSquared>16) { highlight=p; InvalidateVisual(); }
        }
        protected override void OnMouseLeave(MouseEventArgs e)
        {
            base.OnMouseLeave(e); highlight=null; InvalidateVisual();
        }
        protected override void OnRender(DrawingContext drawing)
        {
            base.OnRender(drawing);
            if (ActualWidth<5 || ActualHeight<5 || SystemParameters.HighContrast) return;
            var inner=new Rect(1.5,1.5,ActualWidth-3,ActualHeight-3);
            double radius=Math.Max(0,CornerRadius.TopLeft-1.5);
            var glaze=TryFindResource("Glaze") as Brush;
            var edge=TryFindResource("Lip") as Pen;
            drawing.DrawRoundedRectangle(glaze,edge,inner,radius,radius);
            if (highlight.HasValue) {
                var glint=new RadialGradientBrush(Color.FromArgb(33,240,253,255),Color.FromArgb(0,225,246,255)){
                    MappingMode=BrushMappingMode.Absolute,Center=highlight.Value,GradientOrigin=highlight.Value,
                    RadiusX=Math.Max(90,Math.Min(175,ActualWidth*.4)),RadiusY=75};
                drawing.DrawRoundedRectangle(glint,null,inner,radius,radius);
            }
        }
    }
}
