"""Exterior modelling and baked paint for FrostLine aircraft, in Blender 5.2.

The parent builds supply the calibrated shells. Geometry here is visual only.
Every group uses a single vertex-colour layer so that a stitched panel, visor
or discoloured exhaust petal does not need its own draw call.
"""
import math
from math import cos, sin, tau
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import blender_kit as K

LAYER = 'Patina'


def linear(rgb):
    return tuple(((c / 255 + .055) / 1.055) ** 2.4 for c in bytes.fromhex(rgb))


def paint(name, rough=.58, metal=.05):
    m = K.material(name, (1, 1, 1), rough=rough, metal=metal)
    tree = m.node_tree
    if not tree.nodes.get(LAYER):
        colour = tree.nodes.new('ShaderNodeVertexColor')
        colour.name = colour.layer_name = LAYER
        colour.location = (-400, 80)
        tree.links.new(colour.outputs[0], tree.nodes['Principled BSDF'].inputs['Base Color'])
    return m


class Batch:
    """Editable disconnected parts in one mesh. Keep hard edges on prisms."""
    def __init__(self):
        self.vertices, self.faces, self.colours = [], [], []

    def add(self, part, tint):
        points, faces = part
        offset = len(self.vertices)
        self.vertices.extend(points)
        self.faces.extend(tuple(i + offset for i in f) for f in faces)
        self.colours.extend([linear(tint)] * len(faces))

    def mesh(self, name, coll, mat, parent=None, crew=False):
        obj = K.mesh_object(name, self.vertices, self.faces, coll, mat, recalc=False)
        obj.parent = parent
        if crew:
            obj['role'] = 'crew'
        me = obj.data
        K.sharpen_by_angle(obj, 39)
        layer = me.color_attributes.new(name=LAYER, type='BYTE_COLOR', domain='CORNER')
        for p, tint in zip(me.polygons, self.colours, strict=True):
            p.use_smooth = True
            for i in p.loop_indices:
                layer.data[i].color = (*tint, 1)
        return obj


def oval(center, radii, seg=12, rings=7):
    return K.transform(K.sphere((0, 0, 0), 1, seg, rings),
                       Matrix.Translation(center) @ Matrix.Diagonal((*radii, 1)))


def upholstery(scenery, pilot, visor, y, z, hornet=False):
    """An empty chair in the hangar and a seated, helmeted figure in flight."""
    def chair(part, tint):
        scenery.add(K.translate(part, (0, y, z)), tint)

    def crew(part, tint):
        pilot.add(K.translate(part, (0, y, z)), tint)

    if hornet:
        chair(K.box(0, .21, -.28, .46, .16, .67), '292d30')
        chair(K.box(0, .205, .018, .305, .225, .245), '31383b')
        chair(K.box(0, .075, -.26, .384, .135, .39), '484c3e')
    for side in (-1, 1):
        chair(K.box(.154*side, .196, .038, .032, .194, .15), '171e21')
        chair(K.box(.16*side, .087, .064, .023, .031, .047), 'c69540')
        chair(K.box(.212*side, .17, -.242, .036, .105, .47), '4c5154')
        chair(K.box(.112*side, .006, -.25, .045, .018, .334), '85816a')
        chair(K.box(.112*side, -.007, -.24, .057, .021, .049), '858c8a')
        crew(K.sweep([(.121*side, .047, -.129), (.135*side, -.087, -.167),
                      (.095*side, -.144, -.317)], .026, 5), '8a8976')
        crew(oval((.196*side, -.054, -.291), (.077, .105, .153), 8, 5), '535b47')
        # Sleeves below the elbow and gloved hands in the cockpit tub.
        forearm = [(.196*side, -.067, -.316), (.207*side, -.098, -.411),
                   (.169*side, -.233, -.38), (.126*side, -.317, -.353)]
        crew(K.sweep(forearm, .052, 7), '444d3e')
        crew(oval((.123*side, -.336, -.354), (.044,.073,.042), 7, 4), '30352f')
        crew(K.box(.127*side, -.135, -.229, .055, .026, .041), '797e78')
        crew(K.box(.125*side, -.014, .005, .026, .074, .079), '434443')
    crew(oval((0, -.017, -.285), (.21, .148, .21), 10, 6), '454c3d')
    crew(oval((0, 0, .006), (.129, .148, .142), 16, 9), 'b0b2ac' if hornet else 'd6d5cb')
    crew(oval((0, -.132, -.056), (.079, .076, .063), 9, 5), '393f3a')
    crew(K.sweep([(0, -.168, -.073), (.033, -.199, -.13),
                  (.106, -.182, -.204), (.164, -.14, -.256)], .021, 7), '2a2e28')
    visor.add(oval((0, y-.066, z+.015), (.132, .115, .083), 14, 7), '14252e')


def cockpit(coll, model, parent=None):
    tub, crew, glass = Batch(), Batch(), Batch()
    hornet = model == 'fa18c'
    stations = [(-3.345, 1.237)] if hornet else [(-5.66, 3.636), (-4.115, 3.756)]
    if hornet:
        # The reference mesh had an open void between the canopy sills.
        tub.add(K.box(0, -3.632, .641, .795, 1.584, .213), '141a20')
        tub.add(K.box(0, -3.003, .941, .678, .236, .499), '22272c')
        tub.add(K.box(0, -3.957, .859, .689, .265, .24), '1f2529')
        tub.add(K.prism([(-4.84,.803),(-4.49,.931),(-3.93,.986),(-3.77,.939),
                         (-3.81,.809),(-4.42,.668)], -.291, .291, 'YZ'), '1f2529')
        for side in (-1,1):
            tub.add(K.sweep([(.285*side,-4.47,.933),(.302*side,-4.09,.972),
                             (.294*side,-3.82,.952)],.017,6), '393d40')
        for side in (-1, 1):
            tub.add(K.box(side*.325, -3.495, .787, .135, .921, .188), '242629')
            tub.add(K.box(side*.16, -3.816, .884, .184, .017, .132), '203b3b')
            for k in range(9):
                tub.add(K.box(side*.33, -3.75 + k*.065, .884, .066, .019, .012), '697072')
            tub.add(K.sweep([(side*.123, -4.22, .916), (side*.12, -4.133, 1.082)], .014), '0e151d')
        tub.add(K.box(0, -4.136, 1.014, .233, .013, .124), '42615e')
    for y, z in stations:
        upholstery(tub, crew, glass, y, z, hornet)
    tub.mesh('Cockpit • consoles and harnesses', coll, paint('Cockpit textiles', .73, .035), parent)
    crew.mesh('Aircrew • flight suits and helmets', coll, paint('Flight suit', .65, .04), parent, True)
    glass.mesh('Aircrew • visors', coll, paint('Mirrored visors', .105, .6), parent, True)


def tails(coll, x, y, z, radius, parent=None):
    # Concentric dark recesses and overlapping, slightly varied reflective
    # edges keep both exhausts readable against a bright sky or concrete.
    metal, liner = Batch(), Batch()
    for side in ((-1, 1) if x else (1,)):
        def ring(profile, tint, inward=False):
            v, f = K.lathe([(depth*radius, r*radius) for depth, r in profile],
                           24 if parent else 36, (side*x, y, z), False)
            liner.add((v, f if inward else [tuple(reversed(t)) for t in f]), tint)

        ring([(-.33, 1.005), (.018, 1.01), (.085, .95), (.085, .85)], '403f40')
        ring([(.085, .85), (-.23, .8), (-.36, .63)], '28242a')
        ring([(-.36, .63), (-.39, .56), (-.38, .49)], '50443d')
        ring([(-.38, .49), (-.44, 0)], '120f13')
        for i in range(18):
            def point(k, depth, r):
                a = (i+k)*tau/18
                return side*x + radius*r*cos(a), y + radius*depth, z + radius*r*sin(a)
            verts = [point(k, d, r) for d, r in [(-.39, 1.022), (-.03, 1.03), (.09, .963)]
                     for k in (.025, .485, .945)]
            faces = [(a, a+3, a+4, a+1) for a in (0, 1, 3, 4)]
            metal.add((verts, faces), ['6b6565','555359','777272','69656a'][i%4])
            metal.add(([point(.18, .093, .958), point(.8, .093, .958),
                        point(.8, .093, .857), point(.18, .093, .857)], [(3,2,1,0)]), 'a7a199')
            liner.add(([point(.08, .084, .844), point(.92, .084, .844),
                        point(.8, -.224, .792), point(.18, -.224, .792)], [(3,2,1,0)]),
                      '534842' if i % 2 else '403838')
    liner.mesh('Tail • recessed liners', coll, paint('Heat-stained liner', .79, .19), parent)
    metal.mesh('Tail • brushed petals', coll, paint('Burnished nickel', .36, .72), parent)


def upper_skin(objects):
    vertices, polygons = [], []
    for o in objects:
        n = len(vertices)
        vertices.extend(o.matrix_world @ v.co for v in o.data.vertices)
        polygons.extend(tuple(i+n for i in f.vertices) for f in o.data.polygons)
    return BVHTree.FromPolygons(vertices, polygons)


def panel_lines(coll, tree, model, parent=None):
    # Narrow ribbons are draped onto the actual wing contours. Their outline
    # follows the sweep, access panels and breaks between control surfaces.
    panels = Batch()
    def strip(path, tint, width=.013):
        for a, b in zip(path, path[1:]):
            delta = Vector(b)-Vector(a)
            steps = math.ceil(delta.length/.177)
            across = Vector((-delta.y, delta.x)).normalized() * (width/2)
            verts, faces, valid = [], [], False
            for i in range(steps+1):
                p = Vector(a) + delta*(i/steps)
                pair = []
                for x, y in (p-across, p+across):
                    hit = tree.ray_cast((x, y, 8), (0,0,-1), 12)[0]
                    if hit is not None:
                        pair.append((x, y, hit.z+.004))
                if len(pair) != 2:
                    valid = False
                    continue
                j = len(verts)
                if valid and abs(verts[-1][2]-pair[0][2]) < .085:
                    faces.append((j-2, j, j+1, j-1))
                verts += pair
                valid = True
            if faces:
                panels.add((verts, faces), tint)

    hornet = model == 'fa18c'
    for side in (-1, 1):
        def line(path, tint=None, width=.013):
            strip([(u*side,v) for u,v in path],tint or ('626d78' if hornet else '38414a'),width)
        if hornet:
            line([(1.55, .97), (4.27, 2.05), (5.82, 2.66)], width=.019)
            line([(1.65, 3.18), (4.25, 3.21), (5.82, 3.4)], '465058', .022)
            line([(4.24, 1.56), (4.25, 3.24)], width=.021)
            line([(1.67, 2.65), (3.12, 2.76), (3.12, 1.62)])
            line([(2.33, 1.31), (2.33, 2.70)])
            line([(5.09, 2.4), (5.09, 3.28)])
            line([(1.91, 6.14), (1.91, 7.75), (3.276, 8.316)])
        else:
            line([(2.6,.38), (5.1,2.57), (7.31,4.37)], width=.024)
            line([(2.58,3.96), (4.82,4.54), (7.34,5.28)], '232c35', .031)
            line([(4.82,4.54), (4.69,5.24)], width=.027)
            line([(3.46,1.18), (3.46,4.17)])
            line([(4.52,2.1), (4.52,4.45)])
            line([(5.72,3.08), (5.72,4.8)])
            line([(6.77,3.98), (6.77,5.11)])
            line([(2.49,7.67), (4.44,8.48)])
            line([(3.08,6.49), (3.08,7.91)])
        for i in range(3):
            x = 2.64 + i*.43 if hornet else 3.69+i*.46
            y = 2.08+i*.14 if hornet else 3.04+i*.136
            line([(x-.113,y), (x-.075,y-.051), (x+.075,y-.051), (x+.113,y),
                  (x+.113,y+.22),(x-.113,y+.22),(x-.113,y)])
    panels.mesh('Wings • recessed seam inlays', coll, paint('Seam inlays', .67, .08), parent)


def coating(o, tree, hornet):
    """Bake local contact shading into the existing UV paint, once per vertex."""
    mesh = o.data
    layer = mesh.color_attributes.new(name=LAYER, type='BYTE_COLOR', domain='CORNER')
    matrix = o.matrix_world
    normal = matrix.to_3x3().inverted().transposed()
    directions = [Vector((cos(i*2.4)*.86, sin(i*2.4)*.86, .51)) for i in range(10)]
    values = []
    for v in mesh.vertices:
        point = matrix @ v.co
        n = (normal @ v.normal).normalized()
        rot = n.to_track_quat('Z','Y')
        shadow = 0
        for ray in directions:
            hit = tree.ray_cast(point+n*.012, rot @ ray, .84)[3]
            if hit is not None:
                shadow += (1-hit/.84)
        tone = 1-.057*shadow
        if hornet:
            under = .087*max(0, -n.z)
            base = (.51+under, .575+under, .595+under)
            if 'Fin' in o.name or 'Rudder' in o.name:
                base = (.78, .79, .82)
            if 'Wing' in o.name or 'Flap' in o.name or 'Stabilizer' in o.name or 'Aileron' in o.name:
                base = (.68, .68, .635)
            if o.name in ('RadarBay','NOSECONE01'):
                base = (.465, .48, .48)
        else:
            base = (.97, .99, .91)
            if point.y < -7.31:
                base = (.74, .73, .66)
        values.append(tuple(c*tone for c in base)+(1,))
    for loop in mesh.loops:
        layer.data[loop.index].color = values[loop.vertex_index]
    for m in mesh.materials:
        tree_nodes = m.node_tree
        bsdf = tree_nodes.nodes['Principled BSDF']
        if not bsdf.inputs['Base Color'].is_linked or tree_nodes.nodes.get(LAYER):
            continue
        tex = bsdf.inputs['Base Color'].links[0].from_socket
        attr = tree_nodes.nodes.new('ShaderNodeVertexColor')
        attr.name = attr.layer_name = LAYER
        mul = tree_nodes.nodes.new('ShaderNodeMixRGB')
        mul.blend_type = 'MULTIPLY'
        mul.inputs[0].default_value = 1
        mul.location = (-270,100)
        attr.location = (-540,-180)
        tex.node.location = (-600,240)
        tree_nodes.links.new(tex, mul.inputs[1])
        tree_nodes.links.new(attr.outputs[0], mul.inputs[2])
        tree_nodes.links.new(mul.outputs[0], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = .58
        bsdf.inputs['Metallic'].default_value = .09


def finish(model, parent=None):
    hornet = model == 'fa18c'
    sc = bpy.context.scene
    coll = K.collection('Flight detail • exterior and cabin')
    bpy.context.view_layer.update()
    if hornet:
        body = [o for o in sc.objects if o.type == 'MESH' and not o.hide_render and
                any(m.name.endswith('.jpg') for m in o.data.materials) and
                not o.name.startswith(('Canopy','Gear','LeftGear','RightGear','FrontGear'))]
        canopy = ['CanopyGlas', 'CanopyGlass']
    else:
        body = [bpy.data.objects['J16 fuselage, wings & tail']]
        canopy = ['Windshield glass', 'Canopy glass (opens about rear hinge)']
    tree = upper_skin(body)
    for obj in body:
        coating(obj, tree, hornet)
    for name in canopy:
        obj = bpy.data.objects[name]
        for p in obj.data.polygons:
            p.use_smooth = True
        for material in obj.data.materials:
            shader = material.node_tree.nodes['Principled BSDF']
            shader.inputs['Base Color'].default_value = (.057, .134, .161, 1) if hornet else (.1, .125, .115, 1)
            shader.inputs['Metallic'].default_value = .33
            shader.inputs['Alpha'].default_value = .42
            shader.inputs['Roughness'].default_value = .105
            material.surface_render_method = 'BLENDED'
    cockpit(coll, model, parent)
    panel_lines(coll, tree, model, parent)
    if hornet:
        tails(coll, .5116, 7.373, .064, .488)
    else:
        tails(coll, 1.254, 8.08, 2, .524, parent)
        # Retain the full high-resolution master. Collapse less visible hub
        # faces and close-set frame loops in the real-time export only.
        for o in sc.objects:
            if o.type != 'MESH':
                continue
            ratio = None
            if o.name.startswith('UC_') and 'Hub' in o.name:
                ratio = .4
            elif o.name.startswith('Canopy & windshield'):
                ratio = .53
            elif o.name.startswith('Aircrew • flight'):
                ratio = .75
            if ratio:
                modifier = o.modifiers.new('Display mesh budget', 'DECIMATE')
                modifier.ratio = ratio
                modifier.show_viewport = modifier.show_render = True
    sc['finish'] = 'FrostLine • 2026 flight detail'
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 32
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
    sc.render.resolution_percentage = 100
    bpy.context.view_layer.update()
