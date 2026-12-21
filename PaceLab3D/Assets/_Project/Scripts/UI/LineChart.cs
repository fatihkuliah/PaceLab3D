using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

/// Grafik garis sederhana (UI Toolkit, digambar dengan Painter2D): satu seri data + garis bantu horizontal
/// opsional (mis. target pace, batas zona). Label sumbu ditulis sebagai teks di judul agar tetap ringan.
public class LineChart : VisualElement
{
    readonly List<Vector2> pts;
    readonly Color color;
    readonly float yMin, yMax;
    readonly (float y, Color c)[] guides;
    readonly bool invertY, bars;

    /// invertY: nilai kecil di atas (untuk pace: lebih cepat = lebih tinggi). bars: batang, bukan garis.
    public LineChart(List<Vector2> points, Color color, float yMin, float yMax, bool invertY = false, bool bars = false,
                     params (float y, Color c)[] guides)
    {
        pts = points; this.color = color; this.yMin = yMin; this.yMax = Mathf.Max(yMax, yMin + 1e-3f);
        this.invertY = invertY; this.bars = bars; this.guides = guides;
        AddToClassList("chart");
        generateVisualContent += Draw;
    }

    Vector2 Map(Rect r, float xMin, float xMax, Vector2 p)
    {
        float u = xMax > xMin ? (p.x - xMin) / (xMax - xMin) : 0.5f;
        float v = Mathf.Clamp01((p.y - yMin) / (yMax - yMin));
        if (!invertY) v = 1f - v;
        return new Vector2(r.xMin + u * r.width, r.yMin + v * r.height);
    }

    void Draw(MeshGenerationContext ctx)
    {
        var r = contentRect;
        if (pts.Count == 0 || r.width < 4f) return;
        var p = ctx.painter2D;
        float xMin = pts[0].x, xMax = pts[^1].x;
        if (bars) { xMin -= 0.5f; xMax += 0.5f; }

        p.lineWidth = 1f;
        foreach (var (y, c) in guides)
        {
            p.strokeColor = c;
            p.BeginPath();
            p.MoveTo(Map(r, xMin, xMax, new Vector2(xMin, y)));
            p.LineTo(Map(r, xMin, xMax, new Vector2(xMax, y)));
            p.Stroke();
        }

        if (bars)
        {
            float w = r.width / (xMax - xMin) * 0.7f;
            p.fillColor = color;
            foreach (var q in pts)
            {
                var top = Map(r, xMin, xMax, q);
                float baseY = invertY ? r.yMin : r.yMax;
                p.BeginPath();
                p.MoveTo(new Vector2(top.x - w / 2f, baseY));
                p.LineTo(new Vector2(top.x - w / 2f, top.y));
                p.LineTo(new Vector2(top.x + w / 2f, top.y));
                p.LineTo(new Vector2(top.x + w / 2f, baseY));
                p.ClosePath();
                p.Fill();
            }
            return;
        }

        p.strokeColor = color;
        p.lineWidth = 2.5f;
        p.lineJoin = LineJoin.Round;
        p.BeginPath();
        p.MoveTo(Map(r, xMin, xMax, pts[0]));
        for (int i = 1; i < pts.Count; i++) p.LineTo(Map(r, xMin, xMax, pts[i]));
        p.Stroke();
    }
}
