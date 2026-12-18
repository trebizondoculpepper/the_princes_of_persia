"""Offscreen GLSL renderer for Blender shots with rigid topology."""

import io
from pathlib import Path

import bpy
import moderngl as gl
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image

VERTEX = """
#version 330
uniform mat4 projection;
uniform vec2 grid;
in vec3 position;
in vec2 tex;
out vec3 world;
noperspective out vec2 uv;
void main(){
    vec4 p=projection*vec4(position,1.);
    // Quantize post-projection xy, keeping depth and homogeneous w intact.
    p.xy=floor((p.xy/p.w)*grid*.5+.5)*2./grid*p.w;
    gl_Position=p;
    uv=tex;
    world=position;
}
"""
FRAGMENT = """
#version 330
in vec3 world;
noperspective in vec2 uv;
uniform sampler2D surface;
uniform vec3 tint;
out vec4 pixel;
const int dither[16]=int[16](-4,0,-3,1,2,-2,3,-1,-3,1,-4,0,3,-1,2,-2);
void main(){
    vec3 N=normalize(cross(dFdx(world),dFdy(world)));
    float key=max(0.,dot(N,normalize(vec3(-.55,-.55,.75))));
    float sky=clamp(.5+.5*N.z,0.,1.);
    vec3 light=vec3(.63,.62,.67)+.19*sky+vec3(.34,.30,.25)*key;
    vec3 c=texture(surface,uv).rgb*tint*light;
    ivec2 xy=ivec2(gl_FragCoord.xy);
    float delta=float(dither[(xy.x&3)+4*(xy.y&3)]);
    pixel=vec4(clamp(floor((255.*c+delta)/8.),0.,31.)/31.,1.);
}
"""


class Shot:
    def __init__(self, path, size=(180, 320)):
        bpy.ops.wm.open_mainfile(filepath=str(Path(path).resolve()))
        self.scene = scene = bpy.context.scene
        self.ctx = ctx = gl.create_standalone_context(require=330)
        ctx.enable(gl.DEPTH_TEST)
        self.size = size
        self.fb = ctx.simple_framebuffer(size, components=3)
        self.fb.use()
        self.shader = ctx.program(vertex_shader=VERTEX, fragment_shader=FRAGMENT)
        self.shader["grid"].value = size
        self.textures = {}
        self.draw = []
        scene.frame_set(scene.frame_start)
        import bmesh  # bpy initializes this module on import.

        # Split long room quads so the affine distortion stays local.
        for ob in scene.objects:
            if (
                ob.type != "MESH"
                or ob.parent
                or len(ob.data.polygons) != 1
                or not ob.data.uv_layers
            ):
                continue
            if max(ob.dimensions) < 1.5:
                continue
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            bmesh.ops.subdivide_edges(
                bm, edges=list(bm.edges), cuts=7, use_grid_fill=True
            )
            bm.to_mesh(ob.data)
            bm.free()
        bpy.context.view_layer.update()
        self.graph = bpy.context.evaluated_depsgraph_get()
        cam = scene.camera
        self.camera_pose = cam.matrix_world.copy()
        self.projection = cam.calc_matrix_camera(self.graph, x=size[0], y=size[1])
        for ob in scene.objects:
            if (
                ob.type != "MESH"
                or ob.hide_render
                or all(g.hide_render for g in ob.users_collection)
            ):
                continue
            mesh = ob.evaluated_get(self.graph).data
            if not mesh.polygons:
                continue
            mat = mesh.materials[0]
            if mat not in self.textures:
                self.textures[mat] = self.material(mat)
            # Each generated mesh uses one material and stable triangles.
            mesh.calc_loop_triangles()
            count = len(mesh.loop_triangles) * 3
            ids = np.empty(count, dtype="i4")
            mesh.loop_triangles.foreach_get("vertices", ids)
            uv = np.zeros((count, 2), dtype="f4")
            if mesh.uv_layers.active:
                loops = np.empty(count, dtype="i4")
                mesh.loop_triangles.foreach_get("loops", loops)
                coords = np.empty((len(mesh.loops), 2), dtype="f4")
                mesh.uv_layers.active.data.foreach_get("uv", coords.ravel())
                uv[:] = coords[loops]
            pts = np.empty((len(mesh.vertices), 3), dtype="f4")
            buf = ctx.buffer(reserve=count * 12)
            vao = ctx.vertex_array(
                self.shader, [(buf, "3f", "position"), (ctx.buffer(uv), "2f", "tex")]
            )
            self.draw.append((ob, mat, ids, pts, buf, vao))
        self.first = True

    def material(self, mat):
        color = mat.diffuse_color[:3]
        tex = Image.new("RGB", (1, 1), "white")
        if mat.use_nodes:
            base = mat.node_tree.nodes.get("Principled BSDF").inputs[0]
            if base.is_linked:
                im = base.links[0].from_node.image
                tex = Image.open(io.BytesIO(im.packed_file.data)).convert("RGB")
                tex.thumbnail((1024, 1024), Image.Resampling.LANCZOS)
                color = (1.0, 1.0, 1.0)
            else:
                color = base.default_value[:3]
        surface = self.ctx.texture(
            tex.size, 3, tex.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes()
        )
        surface.filter = (gl.NEAREST, gl.NEAREST)
        surface.repeat_x = surface.repeat_y = False
        return surface, tuple(x ** (1 / 2.2) for x in color)

    def render(self, frame, focus=2.0, seconds=0.0):
        self.scene.frame_set(frame)
        # Travel sideways around the subject and ease closer. Keep the
        # optical axis on the same mark for stable framing and real parallax.
        pivot = self.camera_pose @ Vector((0, 0, -focus))
        pose = (
            Matrix.Translation(pivot)
            @ Matrix.Rotation(seconds * 0.006, 4, "Z")
            @ Matrix.Translation(-pivot)
            @ self.camera_pose
        )
        pose.translation = pose.translation.lerp(pivot, seconds * 0.004)
        matrix = self.projection @ pose.inverted()
        self.shader["projection"].write(np.array(matrix, dtype="f4").T.tobytes())
        self.fb.clear(0.96, 0.83, 0.62)
        current = None
        for ob, mat, ids, pts, buf, vao in self.draw:
            if self.first or ob.parent or ob.animation_data:
                evaluated = ob.evaluated_get(self.graph)
                evaluated.data.vertices.foreach_get("co", pts.ravel())
                world = np.asarray(evaluated.matrix_world, dtype="f4")
                buf.write(((pts @ world[:3, :3].T + world[:3, 3])[ids]).tobytes())
            if mat != current:
                surface, tint = self.textures[mat]
                surface.use()
                self.shader["tint"].value = tint
                current = mat
            vao.render()
        self.first = False
        return Image.frombytes(
            "RGB", self.size, self.fb.read(components=3, alignment=1)
        ).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
