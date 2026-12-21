using UnityEngine;

/// Bendera finish kotak-kotak dengan simulasi kain Unity (Cloth): mesh grid dibuat procedural, sisi tiang dikunci,
/// sisanya bebas digerakkan gravitasi + angin (gaya tetap + hembusan acak).
public static class ClothFlag
{
    const int Cols = 16, Rows = 10;
    const float W = 1.5f, H = 0.95f, PoleH = 3.2f;
    const float WindAcc = 7f, GustAcc = 9f;              // m/s²: angin sedang (gravitasi 9,81 masih membuat bendera melengkung)

    public static GameObject Create(Vector3 groundPos, Vector3 flagDir, Material poleMat, Material flagMat)
    {
        var root = new GameObject("FinishFlag");
        root.transform.position = groundPos;

        var pole = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
        Object.Destroy(pole.GetComponent<Collider>());
        pole.name = "Pole";
        pole.transform.SetParent(root.transform, false);
        pole.transform.localPosition = new Vector3(0f, PoleH / 2f, 0f);
        pole.transform.localScale = new Vector3(0.06f, PoleH / 2f, 0.06f);
        pole.GetComponent<Renderer>().sharedMaterial = poleMat;

        var flag = new GameObject("Flag");
        flag.transform.SetParent(root.transform, false);
        flag.transform.localPosition = new Vector3(0f, PoleH - 0.05f, 0f);
        flag.transform.rotation = Quaternion.LookRotation(Vector3.Cross(flagDir, Vector3.up), Vector3.up);
        var smr = flag.AddComponent<SkinnedMeshRenderer>();
        smr.sharedMesh = GridMesh();
        smr.sharedMaterial = flagMat;
        smr.updateWhenOffscreen = true;

        var cloth = flag.AddComponent<Cloth>();
        var coef = cloth.coefficients;
        var verts = smr.sharedMesh.vertices;
        for (int i = 0; i < coef.Length; i++)
            coef[i].maxDistance = verts[i].x < 0.01f ? 0f : 10f;     // kolom di tiang terikat, sisanya bebas
        cloth.coefficients = coef;
        cloth.stretchingStiffness = 0.95f;
        cloth.bendingStiffness = 0.2f;
        cloth.damping = 0.1f;
        cloth.friction = 0.5f;
        cloth.useGravity = true;
        // angin dari arah tiang (bendera membentang) sedikit menyamping; hembusan acak membuatnya berkibar
        var wind = (flagDir.normalized + 0.35f * Vector3.Cross(Vector3.up, flagDir).normalized).normalized;
        cloth.externalAcceleration = wind * WindAcc;
        cloth.randomAcceleration = new Vector3(GustAcc, GustAcc * 0.5f, GustAcc);
        cloth.worldVelocityScale = 0f;
        return root;
    }

    /// Grid W×H, x = jarak dari tiang, y ke bawah. Satu sisi: material bendera dirender dua sisi (Render Face = Both).
    static Mesh GridMesh()
    {
        int n = (Cols + 1) * (Rows + 1);
        var v = new Vector3[n];
        var uv = new Vector2[n];
        for (int r = 0; r <= Rows; r++)
            for (int c = 0; c <= Cols; c++)
            {
                int i = r * (Cols + 1) + c;
                v[i] = new Vector3(c * W / Cols, -r * H / Rows, 0f);
                uv[i] = new Vector2(c / (float)Cols, 1f - r / (float)Rows);
            }
        var t = new int[Cols * Rows * 6];
        int k = 0;
        for (int r = 0; r < Rows; r++)
            for (int c = 0; c < Cols; c++)
            {
                int a = r * (Cols + 1) + c, b = a + 1, d = a + Cols + 1, e = d + 1;
                t[k++] = a; t[k++] = b; t[k++] = d; t[k++] = b; t[k++] = e; t[k++] = d;
            }
        var m = new Mesh { name = "FlagGrid", vertices = v, uv = uv, triangles = t };
        m.RecalculateNormals();
        m.RecalculateBounds();
        return m;
    }

    /// Tekstur kotak-kotak hitam-putih (bendera finish), dibuat procedural.
    public static Texture2D Checker(int cells = 8)
    {
        var tex = new Texture2D(cells, cells * 2 / 3, TextureFormat.RGBA32, false) { filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp, name = "T_Checker" };
        for (int y = 0; y < tex.height; y++)
            for (int x = 0; x < tex.width; x++)
                tex.SetPixel(x, y, (x + y) % 2 == 0 ? Color.white : new Color(0.06f, 0.06f, 0.06f));
        tex.Apply();
        return tex;
    }
}
