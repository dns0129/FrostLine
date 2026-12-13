"""Editable, outward-facing paint geometry. Local +U always reads left to right."""
from math import sin, cos, tau
from mathutils import Vector
from airframe_finish import Batch, paint, upper_skin


def star(radius):
    return [(radius * (1 if i%2 == 0 else .381966) * -sin(i*tau/10),
             radius * (1 if i%2 == 0 else .381966) * cos(i*tau/10)) for i in range(10)]


def rectangle(x0, y0, x1, y1):
    return [(x0,y0), (x1,y0), (x1,y1), (x0,y1)]


def roundel(batch, project, width, american=False, curved=False):
    """project maps right/up/depth in metres to the local airframe surface."""
    def fill(path, tint, layer):
        if curved and len(path) == 4 and abs(path[0][0]) > .4:
            # Fit long horizontal bars over the changing thickness of the fin.
            a,b,c,d = path
            for j in range(6):
                section = [tuple(x+(y-x)*t/6 for x,y in zip(p,q))
                           for p,q,t in [(a,b,j),(a,b,j+1),(d,c,j+1),(d,c,j)]]
                vertices = [project(u*width/5.2,v*width/5.2,.0025*layer) for u,v in section]
                batch.add((vertices,[(0,1,2,3)]),tint)
            return
        vertices = [project(u*width/5.2,v*width/5.2,.0018*layer) for u,v in path]
        batch.add((vertices,[tuple(range(len(vertices)))]),tint)

    if american:
        ink, highlight = '3f4651','959ba0'
        fill(rectangle(-2.6,-.4,2.6,.4),ink,0)
        fill(rectangle(-2.47,-.29,2.47,.29),highlight,1)
        fill(rectangle(-2.47,-.095,2.47,.095),ink,2)
        fill([(cos(tau*i/30),sin(tau*i/30)) for i in range(30)],ink,3)
        fill(star(.9),highlight,4)
        return
    gold, red = 'ffd35b', 'ca1826'
    # Leave air between both tapered bars and the star. Full-size outlines
    # preserve the border and character counters even at grazing angles.
    for side in (-1,1):
        def bar(points):
            pts = [(side*x,y) for x,y in points]
            return pts if side>0 else pts[::-1]
        fill(bar([(.53,-.235),(2.6,-.235),(2.6,.235),(1.008,.235)]),gold,0)
        fill(bar([(.68,-.173),(2.54,-.173),(2.54,.173),(1.028,.173)]),red,1)
    fill(star(1.08),gold,0)
    fill(star(.92),red,1)
    # Hand-cut 八 and 一. Their paths live on the outside of each surface.
    fill([(-.322,-.11),(-.254,-.012),(-.22,.103),(-.155,.087),
          (-.201,-.031),(-.28,-.125)],gold,2)
    fill([(-.155,.137),(-.077,.137),(-.048,.024),(.013,-.071),
          (-.042,-.109),(-.099,-.02),(-.128,.088),(-.155,.088)],gold,2)
    fill(rectangle(.039,-.008,.313,.053),gold,2)


def attach(batch, collection, root, american=False):
    obj = batch.mesh('Stars and bars' if american else '八一 • wing and fin insignia',
                     collection, paint('Insignia lacquer', .58, .025),root)
    obj['role'] = 'national-markings'
    obj['design'] = 'stars-bars' if american else '八一'
    return obj


def j16_markings(hull, collection, root):
    tree = upper_skin([hull])
    marks = Batch()
    def stamp(center, right, up, width):
        n = right.cross(up).normalized()
        def project(x,y,z):
            p = Vector(center)+right*x+up*y
            hit = tree.ray_cast(p+n*.12, -n, .23)[0]
            if hit is None:
                raise ValueError(f'Missing paint surface at {p}')
            return hit + n*(.007+z)
        roundel(marks,project,width,curved=abs(n.x)>.9)
    for side in (-1,1):
        stamp((2.245*side,5.75,4.27),Vector((0,side,0)),Vector((0,0,1)),1.22)
        for face in (-1,1):
            # The long axis follows the sweep, with the star pointing forward.
            stamp((5.88*side,4.19,2.56+.074*face),
                  Vector((-.866*face,-.5*face*side,0)), Vector((.5*side,-.866,0)),1.40)
    attach(marks,collection,root)
