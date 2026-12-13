"""Shared decorative surface for existing FrostLine game props.

Use a repeating cylindrical UV and a small packed, hand-authored pattern.
The markings are fictional artwork, independent of model designation.
"""
import math
import bpy
import numpy as np

W, H = 2048, 256


def enamel():
    # Work in texture pixels. Keep the panel mask continuous at the unwrap seam.
    y, x = np.indices((H, W))
    rng = np.random.default_rng(173)
    value = (.91 + .018*np.sin(x*.04) + .013*np.sin(y*math.tau/H*7)
             + rng.normal(0., .009, (H, W)))
    pic = np.ones((H, W, 4), dtype=np.float32)
    pic[:, :, :3] = value[:, :, None] * np.array([.962, .984, .99])
    def ink(mask, colour):
        pic[mask, :3] = colour
    v = y % 128
    for edge in (154, 277, 421, 727, 1094, 1447, 1669, 1934, 1995):
        falloff = np.exp(-abs(x-edge)/9.)
        pic[:, :, :3] *= 1-.23*falloff[:, :, None]
        ink(abs(x-edge)<2, (.15, .172, .19))
        ink(abs(x-edge-3)<2, (.95, .95, .97))
        ink((x-edge-9)**2 + ((y%16)-8)**2 < 5, (.29,.31,.33))
    for start, end, colour in [
        (427,444,(.76,.432,.068)), (449,453,(.233,.187,.129)),
        (1100,1114,(.205,.161,.137)), (1454,1467,(.182,.248,.31)),
        (1938,1989,(.293,.315,.338))]:
        ink((x>=start)&(x<=end),colour)
    # Abstract paint chips, label blocks, tiny lines of unreadable type.
    for u in (324, 535, 820, 1262, 1520, 1790):
        ink((abs(x-u)<29)&(abs(v-63)<12),(.692,.72,.73))
        ink((abs(x-u)<25)&(v>54)&(v<60),(.105,.117,.13))
        for row in range(3):
            ink((x>u-25)&(x<u+22-row*4)&(abs(v-63-4*row)<2)&(x%7!=1),(.17,.193,.22))
        ink((abs(x-u)<10)&(v>18)&(v<24),(.235,.262,.29))
    # Reserve the final few columns for the flat, unmarked surfaces.
    pic[:, -16:, :3] = (.68, .72, .74)
    image = bpy.data.images.new('FrostLine • satin enamel', width=W, height=H, alpha=False)
    image.pixels.foreach_set(pic.ravel())
    image.update()
    image.pack()
    return image


class PropPaint:
    def __init__(self):
        self.image = enamel()

    def finish(self, part, length, game=False):
        mat = part.data.materials[0] if part.data.materials else None
        if not mat or mat.name not in ('Missile body white', 'Missile body light grey'):
            return
        tree = mat.node_tree
        if not tree.nodes.get('Enamel'):
            tex = tree.nodes.new('ShaderNodeTexImage')
            tex.name = 'Enamel'
            tex.location = (-420,180)
            tex.image = self.image
            p = tree.nodes['Principled BSDF']
            tree.links.new(tex.outputs['Color'], p.inputs['Base Color'])
            p.inputs['Roughness'].default_value = .47
            p.inputs['Metallic'].default_value = .165

        me = part.data
        uv = me.uv_layers.new(name='Enamel')
        tube = part.name.endswith(' body')
        for face in me.polygons:
            xyz = [me.vertices[k].co for k in face.vertices]
            angles = [math.atan2(p.z, -p.x if game else p.x)/math.tau + .5 for p in xyz]
            wrap = max(angles)-min(angles) > .5
            for i, p, angle in zip(face.loop_indices, xyz, angles):
                if wrap and angle < .5:
                    angle += 1
                u = .5 + (-p.y if game else p.y) / length
                uv.data[i].uv = (u*.982+.004, angle) if tube else (.996, .5)
        if not tube and not game:
            # Catch studio highlights at the edges of flat panels. The modifier
            # is retained on the editable source, evaluated at GLB export.
            bevel = part.modifiers.new('Painted edge highlight', 'BEVEL')
            bevel.width = .0019
            bevel.segments = 2
            bevel.harden_normals = True
            bevel.limit_method = 'ANGLE'
