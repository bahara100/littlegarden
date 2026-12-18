# Run from Windows PowerShell with ffmpeg on PATH. This composes review boards only.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$refs = @("System.Drawing")
if ($PSVersionTable.PSEdition -eq 'Core') {
    $refs += @("System.Drawing.Common","System.Drawing.Primitives","System.Diagnostics.Process","System.ComponentModel.Primitives")
    $refs += [System.Drawing.Bitmap].Assembly.GetReferencedAssemblies().Name | Where-Object { $_ -like "System.Private.Windows.*" }
}
Add-Type -ReferencedAssemblies $refs -TypeDefinition @'
using System;
using System.IO;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Imaging;
using System.Drawing.Text;
using System.Collections.Generic;

public static class SnowReview {
    static string art;
    static string[] mode = {"idle","walk","walk","walk","walk","sit"};
    static string[] rows = {"정지","걷기 1","걷기 2","걷기 3","걷기 4","앉기"};
    static string[] versions = {"v1","96-v1","96-v2"};
    static string[] names = {"128 원본","승인 96 V1","96 V2","공통 베이스"};
    static Color ink = Color.FromArgb(29,40,61), slate = Color.FromArgb(83,98,120),
                 paper = Color.FromArgb(247,249,252), ground = Color.FromArgb(209,221,230),
                 mark = Color.FromArgb(9,105,100), white = Color.White;
    static void Rect(Graphics g, Color color, int x,int y,int w,int h) {
        using(var b = new SolidBrush(color)) g.FillRectangle(b,x,y,w,h);
    }
    static void Label(Graphics g, string text, int x,int y, float size, Color color, bool center, bool bold) {
        using(var f = new Font("Malgun Gothic",size,bold?FontStyle.Bold:FontStyle.Regular,GraphicsUnit.Pixel))
        using(var b = new SolidBrush(color))
        using(var fmt = new StringFormat()) {
            fmt.Alignment=center?StringAlignment.Center:StringAlignment.Near;
            fmt.LineAlignment=StringAlignment.Center;
            g.DrawString(text,f,b,x,y,fmt);
        }
    }
    static string Src(string m, string d, int v) {
        if(v==3 && m=="sit") return Path.Combine(art,d=="se"?"garden-body-sit-friends-v1":"garden-body-sit-ne-v1","sit-"+d+".png");
        if(v==3) return Path.Combine(art,d=="se"?"garden-body-walk-se-v20":"garden-body-walk-ne-v8","walk.png");
        return Path.Combine(art,"snow-white-"+m+"-"+versions[v],m+"-"+d+".png");
    }
    // Every source pixel covers an exact integer rectangle. No smoothing or resampling.
    static void Blit(Graphics g, Bitmap sheet, int n,int scale,int x,int y,int sx,int sy,int w,int h) {
        int cell=sheet.Height, dx=cell==96?16:0, dy=cell==96?24:0;
        using(var b = new SolidBrush(ink)) {
            for(int j=0;j<h;j++) {
                int yy=sy+j-dy;
                if(yy<0 || yy>=cell) continue;
                for(int i=0;i<w;i++) {
                    int xx=sx+i-dx;
                    if(xx<0 || xx>=cell) continue;
                    Color c=sheet.GetPixel(n*cell+xx,yy);
                    if(c.A==0) continue;
                    b.Color=c;
                    g.FillRectangle(b,x+scale*i,y+scale*j,scale,scale);
                }
            }
        }
    }
    static string Side(string d) {return d=="se"?"앞모습  SE":"뒷모습  NE";}
    static void Board(string d) {
        const int width=1392, height=1884;
        using(var bmp = new Bitmap(width,height))
        using(var g=Graphics.FromImage(bmp)) {
            g.Clear(paper);
            g.TextRenderingHint=TextRenderingHint.AntiAliasGridFit;
            Label(g,"스노우화이트   /   "+Side(d),24,37,29,ink,false,true);
            string note = "정지 V2 승인본      /      걷기 4컷과 앉기 명암 검수      ·      목부터 부츠까지 5배 확대";
            Label(g,note,583,36,18,slate,false,false);
            for(int v=0;v<3;v++) {
                int x=88+432*v;
                Rect(g,v==2?mark:ink,x,76,424,52);
                Label(g,names[v],x+18,101,22,white,false,true);
                Label(g,"전신 1배     /     몸 5배",x+227,101,16,white,false,false);
            }
            for(int r=0;r<6;r++) {
                int y=136+288*r;
                Label(g,rows[r],43,y+140,18,ink,true,true);
                for(int v=0;v<3;v++) {
                    int x=88+432*v;
                    Rect(g,ground,x,y,424,280);
                    Rect(g,Color.FromArgb(187,202,214),x+98,y+23,1,234);
                    using(var sheet = new Bitmap(Src(mode[r],d,v))) {
                        int n=mode[r]=="walk"?r-1:0;
                        Blit(g,sheet,n,1,x+3,y+76,16,0,92,128);
                        Blit(g,sheet,n,5,x+102,y+5,27,64,64,54);
                    }
                }
            }
            bmp.Save(Path.Combine(art,"snow-white-walk-96-v2","comparison-"+d+".png"),ImageFormat.Png);
        }
    }
    static void Sheet(string action) {
        string[] dirs={"se","sw","ne","nw"};
        int count=action=="walk"?4:1;
        using(var bmp=new Bitmap(count==4?512:256,count==4?512:256))
        using(var g=Graphics.FromImage(bmp)){
            for(int r=0;r<4;r++)
            using(var source=new Bitmap(Src(action,dirs[r],2))){
                int x=count==4?0:(r%2)*128, y=count==4?r*128:(r/2)*128;
                g.DrawImageUnscaled(source,x,y);
            }
            bmp.Save(Path.Combine(art,"snow-white-"+action+"-96-v2",action+"-four.png"),ImageFormat.Png);
        }
    }
    static void Motion(string d,string action) {
        var file=Path.Combine(art,"snow-white-"+action+"-96-v2",action+"-"+d+".gif");
        var info=new ProcessStartInfo("ffmpeg",
            "-v error -y -f image2pipe -framerate 6 -vcodec png -i pipe:0 -filter_complex "+
            "\"[0:v]split[l][r];[l]palettegen=reserve_transparent=0[p];[r][p]paletteuse=dither=none\" "+
            "-loop 0 -final_delay 17 \""+file+"\"");
        info.UseShellExecute=false;
        info.RedirectStandardInput=true;
        info.CreateNoWindow=true;
        using(var proc=Process.Start(info)) {
            using(var stream=proc.StandardInput.BaseStream) {
                for(int n=0;n<(action=="walk"?4:1);n++) {
                    using(var bmp=new Bitmap(784,426))
                    using(var g=Graphics.FromImage(bmp))
                    using(var tmp=new MemoryStream()) {
                        g.Clear(paper);
                        g.TextRenderingHint=TextRenderingHint.SingleBitPerPixelGridFit;
                        Label(g,d.ToUpper(),28,27,16,ink,true,true);
                        Label(g,"1배",28,105,14,slate,true,true);
                        Label(g,"2배",28,298,14,slate,true,true);
                        for(int v=0;v<4;v++) {
                            int x=56+180*v;
                            Rect(g,v==2?mark:ink,x,8,174,36);
                            Label(g,names[v],x+87,25,16,white,true,true);
                            Rect(g,ground,x,48,174,118);
                            Rect(g,ground,x,170,174,246);
                            using(var sh=new Bitmap(Src(action,d,v))) {
                                Blit(g,sh,n,1,x+46,48,20,4,82,118);
                                Blit(g,sh,n,2,x+5,170,20,2,82,123);
                            }
                        }
                        bmp.Save(tmp,ImageFormat.Png);
                        tmp.WriteTo(stream);
                    }
                }
            }
            proc.WaitForExit();
            if(proc.ExitCode!=0) throw new Exception("GIF encode failed");
        }
    }
    public static void Render(string path, string only) {
        art=path;
        foreach(string d in new[]{"se","ne"}) {
            if(String.IsNullOrEmpty(only) || only==d) { Board(d); Motion(d,"walk"); Motion(d,"sit"); }
        }
        Sheet("walk");
        Sheet("sit");
    }
}
'@
$art = (Get-Item -LiteralPath $PSScriptRoot).Parent.Parent.FullName
[SnowReview]::Render($art,$args[0])
