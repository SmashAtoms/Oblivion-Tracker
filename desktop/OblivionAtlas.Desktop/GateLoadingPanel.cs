using System.Drawing.Drawing2D;

namespace OblivionAtlas.Desktop;

internal sealed class GateLoadingPanel : Panel
{
    public GateLoadingPanel() { DoubleBuffered = true; ResizeRedraw = true; }
    protected override void OnPaint(PaintEventArgs e)
    {
        base.OnPaint(e);
        var g=e.Graphics;
        g.SmoothingMode=SmoothingMode.AntiAlias;
        float x=Width/2f, y=Height*.40f;
        using var glow=new GraphicsPath();
        glow.AddEllipse(x-240,y-240,480,480);
        using var halo=new PathGradientBrush(glow) {
            CenterColor=Color.FromArgb(110,150,42,12),
            SurroundColors=new[]{Color.FromArgb(0,16,10,8)}
        };
        g.FillPath(halo,glow);
        using var gate=new GraphicsPath();
        gate.AddBezier(x-66,y+82,x-100,y-25,x-60,y-100,x,y-140);
        gate.AddBezier(x,y-140,x+60,y-100,x+100,y-25,x+66,y+82);
        gate.AddLine(x+66,y+82,x+26,y+32);
        gate.AddBezier(x+26,y+32,x+48,y-22,x+32,y-60,x,y-86);
        gate.AddBezier(x,y-86,x-32,y-60,x-48,y-22,x-26,y+32);
        gate.AddLine(x-26,y+32,x-66,y+82);
        using var ember=new SolidBrush(Color.FromArgb(209,87,37));
        using var edge=new Pen(Color.FromArgb(255,187,98),2);
        g.FillPath(ember,gate);g.DrawPath(edge,gate);
        using var stem=new Pen(Color.FromArgb(238,158,69),10);
        g.DrawLine(stem,x,y-18,x,y+102);
        using var gold=new SolidBrush(Color.FromArgb(229,193,132));
        using var muted=new SolidBrush(Color.FromArgb(174,145,111));
        using var title=new Font("Georgia",28,FontStyle.Regular);
        using var sub=new Font("Segoe UI",10,FontStyle.Regular);
        using var format=new StringFormat { Alignment=StringAlignment.Center };
        g.DrawString("OBLIVION ATLAS",title,gold,new PointF(x,y+146),format);
        g.DrawString("YOUR JOURNEY THROUGH CYRODIIL",sub,muted,new PointF(x,y+198),format);
        using var line=new Pen(Color.FromArgb(105,78,41),1);
        g.DrawLine(line,x-180,y+235,x+180,y+235);
        for(int i=0;i<22;i++) {
            float dx=(i*97%420)-210,dy=(i*61%350)-175;
            using var spark=new SolidBrush(Color.FromArgb(50+i%4*25,235,131,51));
            g.FillEllipse(spark,x+dx,y+dy,2,2);
        }
    }
}
