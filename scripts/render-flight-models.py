"""Blender 5.2 Cycles studio checks of the shipped GLBs, without a game HUD."""
from pathlib import Path
import os
from math import radians
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT/'assets/models'
cards = os.getenv('HANGAR_CARDS') == '1'
OUTPUT = ROOT/('assets/hangar' if cards else 'verification/flight-models')
OUTPUT.mkdir(parents=True, exist_ok=True)


def add_file(path):
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.import_scene.gltf(filepath=str(path))
    return list(bpy.context.selected_objects)


def light(scene, name, centre, point, colour, energy, size):
    data = bpy.data.lights.new(name, 'AREA')
    data.shape = 'RECTANGLE'
    data.size = size
    data.size_y = size*.365
    data.energy = energy
    data.color = colour
    lamp = bpy.data.objects.new(name, data)
    scene.collection.objects.link(lamp)
    lamp.location = point
    lamp.rotation_euler = (Vector(centre)-lamp.location).to_track_quat('-Z','Y').to_euler()


def render(which):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = int(os.getenv('SAMPLES','18'))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 5
    sc.cycles.transparent_max_bounces = 8
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.resolution_x = 1680
    sc.render.resolution_y = 960
    sc.render.resolution_percentage = int(os.getenv('PERCENT','100'))
    sc.render.image_settings.file_format = 'PNG'
    sc.render.filepath = str(OUTPUT/(which+'.png'))
    if cards:
        sc.render.resolution_x, sc.render.resolution_y = 432, 186
        sc.render.film_transparent = True
        sc.render.image_settings.color_mode='RGBA'
    world = sc.world = bpy.data.worlds.new('Cool ambient')
    world.use_nodes = True
    sky = world.node_tree.nodes['Background']
    sky.inputs['Color'].default_value = (.435,.544,.712,1)
    sky.inputs['Strength'].default_value = .42
    props = which=='props'
    if props:
        entries = []
        for filename in sorted((ASSETS/'missiles').glob('*.glb')):
            if filename.name == 'missiles-game.glb':
                continue
            parts = add_file(filename)
            root = next(o for o in parts if not o.parent)
            entries.append((max(o.dimensions.y for o in parts), root))
        for i, (_, root) in enumerate(sorted(entries,key=lambda t:t[0],reverse=True)):
            root.location.x = (i-5)*.89
            root.rotation_euler.z += radians(180)
    else:
        parts = add_file(ASSETS/(which+'.glb'))
        for ob in parts:
            if ob.get('role')=='gear' or ob.name.startswith(('UC_', 'PL-1', 'FA18 airframe material batch 13')):
                ob.hide_render = True
                for child in ob.children_recursive:
                    child.hide_render = True

    bpy.context.view_layer.update()
    visible = [o for o in sc.objects if o.type=='MESH' and not o.hide_render]
    points = [o.matrix_world @ v.co for o in visible for v in o.data.vertices]
    center = Vector((0,0,0))
    scale = .47 if props else {'fa18c':1,'j16':1.25,'k7':1.34,'j20':1.22,'j35':1.03,'f35':.96,'f22':1.08}[which]
    floor_z = min(p.z for p in points)-(.035 if props else 1.52*scale)
    bpy.ops.mesh.primitive_plane_add(size=360, location=(0,0,floor_z))
    mat = bpy.data.materials.new('Matte slate')
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (.036,.052,.075,1)
    bsdf.inputs['Roughness'].default_value = .71
    bpy.context.object.data.materials.append(mat)
    bpy.context.object.hide_render = cards
    def source(name, xyz, colour, lumens, width):
        light(sc,name,center,Vector(xyz)*scale,colour,lumens*scale*scale,width*scale)
    source('Key',(-7, 4, 12),(1,.951,.851),3600,10)
    source('Blue edge',(7,-6,6),(.57,.746,1),4900,8)
    source('Silk strip',(-1, -13, 3),(1,.752,.517),1550,5)
    source('Fill',(3,11,6),(.66,.791,1),1050,5)
    cam = bpy.data.objects.new('Catalogue',bpy.data.cameras.new('Catalogue'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = 'ORTHO'
    direction = Vector({'fa18c':(-.87,1,.525),'j16':(-.98,-.84,.66),
                        'j20':(-.92,1.05,.793),'j35':(.91,1,.674),
                        'f22':(-.85,-1,.932),'f35':(-.927,1,.71),
                        'k7':(.902,1,.655),'props':(-.42,.66,1.43)}[which]).normalized()
    if cards:
        direction=Vector((-1,.34,.64)).normalized()
    q = (-direction).to_track_quat('-Z','Y')
    cam.rotation_euler = q.to_euler()
    # Fit the contours with equal optical margins even for the swept tails.
    axes = [q@Vector((1,0,0)), q@Vector((0,1,0))]
    sizes = []
    for axis in axes:
        lo = min(p.dot(axis) for p in points)
        hi = max(p.dot(axis) for p in points)
        center += axis*((lo+hi)*.5)
        sizes.append(hi-lo)
    cam.location = center+direction*55
    cam.data.ortho_scale = (1.035 if cards else 1.15)*max(sizes[0],sizes[1]*sc.render.resolution_x/sc.render.resolution_y)
    bpy.ops.render.render(write_still=True)


for name in os.getenv('MODELS','fa18c,j16,j20,j35,f35,f22' if cards else 'fa18c,j16,k7,props,j20,j35,f35,f22').split(','):
    render(name)
