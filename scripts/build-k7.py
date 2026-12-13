"""Original, fictional K-7 for the shared wingman/adversary flight mesh."""
from pathlib import Path
from math import sin, cos, pi, tau, copysign
import sys
import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import blender_kit as K
from airframe_finish import Batch, paint, tails, upholstery, oval

scene = K.reset_scene()
air = K.collection('Peregrine • flight surfaces')
root = bpy.data.objects.new('K-7 Peregrine', None)
air.objects.link(root)
root['modelId'] = 'k7'
skin, detail, glints = Batch(), Batch(), Batch()
GREY, BLUE, EDGE = '80909e', '667687', 'a2afba'


def section(x, y, z, rx, rz, power=1, n=32):
    def curve(t):
        return copysign(abs(t)**power, t)
    return [(x+rx*curve(cos(tau*i/n)), y, z-rz*curve(sin(tau*i/n))) for i in range(n)]


def fairing(sections, colours, offset=0, power=1, n=32):
    profiles = [section(offset, y, z, rx, rz, power, n) for y,z,rx,rz in sections]
    for i in range(len(profiles)-1):
        skin.add(K.loft_outlines(profiles[i:i+2], i==0 and not offset, i==len(profiles)-2 and not offset),
                 colours[min(i, len(colours)-1)])


# Shaped nose, clear cockpit sill and a long fillet into the engine fairings.
fairing([(-12.3,-.143,.014,.014), (-11.78,-.114,.175,.131),(-10.82,-.06,.36,.305),
         (-9.53,-.01,.59,.487),(-8.92,.004,.684,.545),(-8.89,.004,.685,.546),
         (-8.24,.038,.747,.605),(-7.22,.055,.847,.708),(-6.4,.044,.875,.723),
         (-5.3,.025,.96,.746),(-4.1,.018,1.08,.805),(-3.4,.012,1.18,.94),
         (-1.85,0,1.34,.955),(0,-.05,1.55,.856),(2,-.08,1.68,.718),
         (4.33,-.117,1.64,.563),(6.5,-.145,1.13,.432),(8.04,-.141,.58,.367),
         (9.47,-.195,.21,.23),(9.74,-.18,.082,.095)],
        ['475564','535f6d','545e68','515d6a','333e48',GREY,GREY,GREY,BLUE,BLUE,
         BLUE,BLUE,GREY,GREY,GREY,BLUE,BLUE,'586877','495867'], power=.91)

wing = [(.63,-6.31, 4.6, .14,.26), (1.15,-4.98,5.14,.123,.308),
        (1.83,-2.26,5.33,.08,.293),(2.6,-.53,5.39,.04,.216),
        (4.02,.82,5.53,-.015,.163),(5.22,1.92,5.65,-.07,.131),
        (6.97,3.46,5.788,-.13,.081),(8.49,4.845,5.916,-.197,.04)]
tail = [(.94,5.82,8.723,.07,.164),(1.7,5.68,9.41,.048,.156),
        (3.074,7.02,9.82,.018,.108),(4.947,8.812,10.026,-.114,.042)]
fin = [(0,4.15,8.73,.0,.179),(.71,4.96,8.83,.008,.153),
       (2.61,6.64,9.145,.012,.09),(3.62,7.586,9.296,0,.037)]


def wing_mesh(profile, side, upright=False):
    chord = [0,.026,.103,.111,.32,.47,.48,.68,.763,.772,.967,1]
    def contour(row,t,upper):
        u, start, end, center, thick = row
        depth = (.045+.955*(4*t*(1-t))**.6*(1.15-.45*t))*thick
        z = center + (depth if upper else -depth*.73)
        y = start+t*(end-start)
        if upright:
            return side*(1.135+.314*u-z),y,.22+.96*u+.314*z
        return side*u,y,z
    for j in range(len(profile)-1):
        a,b = profile[j:j+2]
        for upper in (True,False):
            for i,(t,u) in enumerate(zip(chord,chord[1:])):
                quad = [contour(a,t,upper),contour(b,t,upper),contour(b,u,upper),contour(a,u,upper)]
                colour = (GREY if (i+j)%4 else '7c8e9c') if upper else '939fa9'
                if i in (2,8):
                    colour = '384856'
                elif i==5 or (i==6 and j%3==1):
                    colour = BLUE
                elif i==0:
                    colour=EDGE
                elif i>8:
                    colour='708092'
                if upright and j==2:
                    colour = '405366' if i!=8 else '253448'
                skin.add((quad,[(0,1,2,3) if upper==(side>0) else (3,2,1,0)]),colour)
        for t in (0,1):
            quad = [contour(a,t,False),contour(b,t,False),contour(b,t,True),contour(a,t,True)]
            skin.add((quad,[(0,1,2,3) if (t==0)==(side>0) else (3,2,1,0)]), EDGE)
    end = profile[-1]
    edge = [contour(end,t,False)for t in chord]+[contour(end,t,True)for t in reversed(chord)]
    if side<0:
        edge.reverse()
    skin.add((edge,[tuple(range(len(edge)))]),'373f49')


for side in (-1,1):
    wing_mesh(wing,side)
    wing_mesh(tail,side)
    wing_mesh(fin,side,True)
    fairing([(-1.91,-.377,.592,.578),(-.87,-.33,.682,.683),(1.78,-.275,.734,.806),
             (4.32,-.182,.81,.854),(6.434,-.213,.849,.849),(7.78,-.24,.785,.785),
             (8.273,-.24,.78,.78),(9.097,-.24,.781,.781),(9.52,-.24,.69,.69),(9.67,-.24,.68,.68)],
            ['546477',GREY,BLUE,BLUE,GREY,'64717e','565960','504f50','434340'],side*.97,.91)
    # Faceted, recessed intake lips blending into the belly.
    def lip(scale, dy, dx):
        pts = [(x, y+.29*h, h-.363) for x, y, h in section(0, -2.657+dy, 0,.62*scale,.575*scale,.39,20)]
        return [(x+side*dx, y, h) for x,y,h in pts]
    a,b,c,d = lip(1,0,1.208),lip(.871,.021,1.208),lip(1.103,1.69,1.082),lip(.65,.58,1.115)
    skin.add(K.loft_outlines([a,c],False,False), '778693')
    skin.add(K.loft_outlines([b,a],False,False), EDGE)
    detail.add(K.loft_outlines([d,b],True,False), '121b24')
    detail.add(oval((side*8.5,5.404,-.182),(.062,.546,.077),10,6),'b5433c' if side>0 else '48836d')
    for i in range(6):
        detail.add(K.box(side*.999,5.813+i*.132,.634,.393,.045,.042),'313a43')


def hood(row):
    y, halfwidth, z, height = row
    return [(halfwidth*cos(pi*i/20), y, z+height*sin(pi*i/20)) for i in range(21)]


bows = [hood(row) for row in [(-8.248,.118,.611,.097),(-7.67,.394,.664,.489),(-7.08,.49,.692,.79),
        (-6.86,.52,.699,.85),(-6.42,.555,.706,.937),(-5.849,.562,.712,.968),
        (-5.21,.55,.715,.91),(-4.443,.54,.723,.778),(-3.787,.496,.79,.603),(-2.942,.312,.878,.254)]]
faces = []
for j in range(len(bows)-1):
    for i in range(20):
        k = j*21+i
        faces.append((k,k+21,k+22,k+1))
canopy = K.mesh_object('K7 canopy',[p for bow in bows for p in bow],faces,air,
                       K.material('Champagne canopy',(.12,.147,.158),rough=.091,metal=.3,alpha=.5),
                       smooth=True,recalc=False)
canopy.parent = root
for i in (0,2,8,9):
    skin.add(K.sweep(bows[i],.044 if i==8 else .024,6), '37414e')
for j in (0,20):
    skin.add(K.sweep([bow[j] for bow in bows],.044,6),'34434f')
detail.add(K.box(0,-5.842,.716,.865,3.03,.177),'1e2a32')
detail.add(K.box(0,-5.249,.949,.36,.335,.576),'232931')
detail.add(K.box(0,-6.418,.939,.63,.392,.334),'263035')
upholstery(detail,detail,glints,-5.81,1.35,True)
# A packed repeat tile gives the large flat areas subtle mottling, recessed
# joints and fasteners, with the existing colour layer defining paint blocks.
shell = skin.mesh('K7 • swept shell and stabilizers', air, paint('Peregrine grey',.56,.135),root)
size = 768
v, u = np.indices((size, size))
rng = np.random.default_rng(773)
tone = (.906 + .018*np.sin(u*tau/384+np.cos(v*tau/192)) +
        .016*np.cos(v*tau/256+np.sin(u*tau/128)) + rng.normal(0,.014,u.shape))
for position in (8,227,572):
    d = abs(position-u)
    tone -= .31*(d<1.2) + .13*np.exp(-d/7)
    tone += .08*(d==2)
    tone[(d-5)**2 + (v%15-7)**2 < 2] -= .29
for position in (66,403,715):
    d = abs(position-v)
    tone -= (.31*(d<1.1)+.13*np.exp(-d/6)) * ((u>227) | (position==403))
cover = np.maximum(abs(u-322)-52,abs(v-128)-29)
tone[abs(cover)<1.2] *= .71
tone[(u>368)&(u<394)&(v>265)&(v<284)&(v%4<2)] *= .46
rgba = np.ones((size,size,4),dtype=np.float32)
rgba[:,:,:3] = np.clip(tone,0,1)[:,:,None]
atlas = bpy.data.images.new('Peregrine skin',width=size,height=size,alpha=False)
atlas.pixels.foreach_set(rgba.ravel())
atlas.update()
atlas.pack()
tree = shell.data.materials[0].node_tree
sample = tree.nodes.new('ShaderNodeTexImage')
sample.image = atlas
sample.location = (-600,300)
combine = tree.nodes.new('ShaderNodeMixRGB')
combine.location = (-230,200)
combine.blend_type = 'MULTIPLY'
combine.inputs[0].default_value = 1
tree.links.new(sample.outputs[0], combine.inputs[1])
tree.links.new(tree.nodes['Patina'].outputs[0],combine.inputs[2])
tree.links.new(combine.outputs[0], tree.nodes['Principled BSDF'].inputs['Base Color'])
uv = shell.data.uv_layers.new(name='Skin')
for face in shell.data.polygons:
    drop = max(range(3),key=lambda k: abs(face.normal[k]))
    for i in face.loop_indices:
        point = shell.data.vertices[shell.data.loops[i].vertex_index].co
        uv.data[i].uv = tuple(point[k]/4.86 for k in range(3) if k!=drop)
detail.mesh('K7 • cabin, pilot and inlets',air,paint('Interior',.62,.05),root)
glints.mesh('K7 • visor',air,paint('Visor',.095,.51),root)
tails(air,.97,9.673,-.24,.68,root)
mark = Batch()
for side in (-1,1):
    for y, width in [(7.12,.204),(7.43,.084)]:
        # Flush parallel diagonal stripes on both outboard tail surfaces.
        strip = [(side*(1.135+.314*u+.101), y+.81*(u-2.32)+delta, .22+.96*u-.029)
                 for u,delta in [(2.32,0),(3.15,0),(3.15,width),(2.32,width)]]
        mark.add((strip,[(3,2,1,0) if side>0 else (0,1,2,3)]),'c8d4d9')
mark.mesh('K7 • formation colours',air,paint('Squadron markings'),root)['role']='insignia'
scene.world = bpy.data.worlds.new('Daylight')
scene.world.color = (.56,.67,.79)
scene.render.engine = 'CYCLES'
scene.cycles.samples = 32
light = bpy.data.objects.new('Key',bpy.data.lights.new('Key','SUN'))
scene.collection.objects.link(light)
light.data.energy = 3.1
light.rotation_euler = (.66,-.4,.43)
camera = bpy.data.objects.new('Three quarter',bpy.data.cameras.new('Three quarter'))
scene.collection.objects.link(camera)
camera.location = (19,-29,14)
camera.rotation_euler = (-camera.location).to_track_quat('-Z','Y').to_euler()
scene.camera = camera
bpy.context.preferences.filepaths.save_version = 0
out = ROOT/'assets/models'
(out/'k7-source').mkdir(exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'k7-source/K-7.blend'),compress=True)
root.rotation_euler.z = pi
bpy.ops.export_scene.gltf(filepath=str(out/'k7.glb'),export_format='GLB',export_yup=True,
                          export_apply=True,export_vertex_color='ACTIVE',export_extras=True,
                          export_cameras=False,export_lights=False)
