import math
import Rhino
import Rhino.Geometry as rg
import Rhino.DocObjects as rd
import rhinoscriptsyntax as rs
import scriptcontext as sc
import System
import System.Drawing as SD

# ==============================
# FIXED COLOR PALETTE
# ==============================

PALETTE = {
    (160, 154, 141): "10ASM204 (Stone Taupe)",
    (181, 176, 165): "10ASM203 (Warm Gray)",
    (226, 216, 195): "10ASM202 (Ivory Beige)",
    (194, 193, 192): "10ASM207 (Dusty Gray)",
    (234, 234, 232): "10ASM103 (Chalk White)",
    (244, 244, 245): "10ASM102 (Snow White)",
    (252, 252, 252): "10ASM101 (Pure White)",
    (60, 57, 76): "10ASM206 (Midnight Violet)",
    (115, 114, 119): "10ASM205 (Slate Gray)",
    (50, 49, 73): "10ASM720 (Twilight Blue)",
    (30, 65, 91): "10ASM719 (Deep Sky)",
    (64, 92, 109): "10ASM715 (Cool Blue)",
    (94, 134, 155): "10ASM714 (Dusty Blue)",
    (103, 151, 153): "10ASM713 (Muted Aqua)",
    (0, 0, 0): "10ASM802 (True Black)",
    (56, 56, 56): "10PSL801 (Dark Charcoal)",
    (234, 215, 211): "10PSI402 (Blush Pink)",
    (243, 231, 227): "10PSI401 (Light Blush)",
    (214, 196, 153): "10PSI303 (Golden Beige)",
    (198, 179, 143): "10PSI301 (Sand Beige)",
    (236, 226, 21): "10ASM901 (Vivid Yellow)",
    (246, 134, 56): "10ASM903 (Bright Tangerine)",
    (134, 204, 214): "10ASM701 (Light Aqua)",
    (62, 172, 197): "10ASM704 (Sky Teal)",
    (32, 119, 164): "10ASM706 (Ocean Blue)",
    (21, 91, 133): "10ASM707 (Deep Blue)",
    (148, 183, 206): "10ASM708 (Soft Blue)",
    (82, 147, 204): "10ASM709 (Azure)",
    (59, 109, 180): "10ASM710 (Cobalt)",
    (39, 50, 110): "10ASM711 (Indigo)",
    (88, 193, 188): "10ASM607 (Aqua Green)",
    (39, 147, 134): "10ASM608 (Seafoam)",
    (30, 105, 100): "10ASM609 (Dark Aqua)",
    (154, 159, 110): "10ASM606 (Olive Gray)",
    (143, 198, 165): "10ASM601 (Mint Olive)",
    (116, 158, 106): "10ASM603 (Leafy Green)",
    (67, 131, 76): "10ASM604 (Forest)",
    (38, 89, 45): "10ASM605 (Deep Forest)",
    (42, 72, 82): "10ASM721 (Night Teal)",
    (204, 192, 158): "10ASM301 (Pale Sand)",
    (206, 185, 120): "10ASM302 (Desert Tan)",
    (178, 159, 106): "10ASM303 (Khaki)",
    (136, 102, 47): "10ASM304 (Golden Brown)",
    (114, 84, 41): "10ASM305 (Brown Sugar)",
    (73, 53, 25): "10ASM306 (Walnut)",
    (40, 31, 17): "10ASM307 (Dark Walnut)",
    (232, 220, 212): "10ASM401 (Pale Peach)",
    (181, 124, 77): "10ASM403 (Copper Tan)",
    (154, 91, 37): "10ASM404 (Burnt Sienna)",
    (11, 13, 14): "10ASM801 (Graphite Black)",
    (142, 123, 133): "10ASM501 (Dusty Mauve)",
    (114, 93, 110): "10ASM502 (Muted Purple)",
    (62, 51, 60): "10ASM504 (Dark Mauve)",
    (150, 32, 41): "10ASM908 (Crimson Red)",
    (175, 58, 37): "10ASM906 (Fiery Red)",
    (169, 33, 43): "10ASM907 (Ruby Red)"
}

# ==============================
# NEAREST COLOR
# ==============================

def nearest_palette_color(r, g, b):
    best_rgb = None
    best_dist = None
    for pr, pg, pb in PALETTE.keys():
        dr = r - pr
        dg = g - pg
        db = b - pb
        dist = dr*dr + dg*dg + db*db
        if best_dist is None or dist < best_dist:
            best_dist = dist
            best_rgb = (pr, pg, pb)
    return best_rgb

# ==============================
# MATERIAL HANDLING
# ==============================

def get_or_create_material(material_cache, rgb):
    if rgb in material_cache:
        return material_cache[rgb]

    mat = rd.Material()
    mat.Name = PALETTE[rgb]
    mat.DiffuseColor = SD.Color.FromArgb(rgb[0], rgb[1], rgb[2])
    mat.SpecularColor = SD.Color.Black
    mat.AmbientColor = SD.Color.FromArgb(rgb[0], rgb[1], rgb[2])

    index = sc.doc.Materials.Add(mat)
    material_cache[rgb] = index
    return index

# ==============================
# TILE CREATION
# ==============================

def create_tile(x0, y0, x1, y1, gap):
    inset = gap * 0.5
    ix0 = x0 + inset
    iy0 = y0 + inset
    ix1 = x1 - inset
    iy1 = y1 - inset

    if ix1 <= ix0 or iy1 <= iy0:
        return None

    pts = [
        rg.Point3d(ix0, iy0, 0),
        rg.Point3d(ix1, iy0, 0),
        rg.Point3d(ix1, iy1, 0),
        rg.Point3d(ix0, iy1, 0),
        rg.Point3d(ix0, iy0, 0)
    ]

    poly = rg.Polyline(pts)
    curve = poly.ToNurbsCurve()
    breps = rg.Brep.CreatePlanarBreps(curve, sc.doc.ModelAbsoluteTolerance)

    if breps and len(breps) > 0:
        return breps[0]
    return None

# ==============================
# MAIN
# ==============================

def main():

    image_path = rs.OpenFileName("Select Image")
    if not image_path:
        return

    width_mm = rs.GetReal("Width (mm)", 1000)
    height_mm = rs.GetReal("Height (mm)", 1000)
    tile_size = rs.GetReal("Tile size (mm)", 10)
    gap = rs.GetReal("Gap (mm)", 0.8)

    if gap >= tile_size:
        print("Gap must be smaller than tile size.")
        return

    bitmap = SD.Bitmap(image_path)
    img_w = bitmap.Width
    img_h = bitmap.Height

    nx = int(math.ceil(width_mm / tile_size))
    ny = int(math.ceil(height_mm / tile_size))

    dx = width_mm / nx
    dy = height_mm / ny

    material_cache = {}
    usage = {}

    rs.EnableRedraw(False)

    for j in range(ny):
        for i in range(nx):

            x0 = i * dx
            x1 = (i+1) * dx
            y0 = j * dy
            y1 = (j+1) * dy

            px = int((float(i)/nx) * img_w)
            py = int((float(j)/ny) * img_h)
            color = bitmap.GetPixel(px, img_h - py - 1)

            nearest = nearest_palette_color(color.R, color.G, color.B)

            brep = create_tile(x0, y0, x1, y1, gap)
            if not brep:
                continue

            attrs = rd.ObjectAttributes()
            attrs.MaterialSource = rd.ObjectMaterialSource.MaterialFromObject
            attrs.MaterialIndex = get_or_create_material(material_cache, nearest)

            sc.doc.Objects.AddBrep(brep, attrs)

            usage[nearest] = usage.get(nearest, 0) + 1

    rs.EnableRedraw(True)
    sc.doc.Views.Redraw()

    print("Mosaic created.")
    print("Top used colors:")
    for rgb, count in sorted(usage.items(), key=lambda x: x[1], reverse=True)[:10]:
        print(PALETTE[rgb], count)

if __name__ == "__main__":
    main()
