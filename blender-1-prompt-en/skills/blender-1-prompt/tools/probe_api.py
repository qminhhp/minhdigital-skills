# -*- coding: utf-8 -*-
"""Ask the REAL Blender what its API looks like, before you write code that depends on it (names change between versions).

    python probe_api.py engines                     render engine ids
    python probe_api.py rna  bpy.context.scene.render         properties of an object (type, default, enum values)
    python probe_api.py rna  bpy.types.ShaderFxGlow           properties of a type (no object needed)
    python probe_api.py node CompositorNodeGlare              inputs / outputs / properties of a compositor node
    python probe_api.py shadernode ShaderNodeBsdfPrincipled   same for a shader node
    python probe_api.py modifier GREASE_PENCIL_NOISE          a Grease Pencil modifier (properties + enums)
    python probe_api.py fx FX_GLOW                            a Grease Pencil shader effect (properties + enums)
    python probe_api.py enum bpy.types.ShaderFxGlow.blend_mode   only the allowed values of one enum property

Run it with the project's Python. It starts Blender through blender_run.py (so it respects the one-Blender-at-a-time lock).
Cheap (a few seconds) and it never renders. Inside Blender the same file does the real work.
"""
import sys

try:
    import bpy  # noqa: F401
    INSIDE = True
except ImportError:
    INSIDE = False


# ---------------------------------------------------------------- inside Blender
def _describe_prop(p, obj=None):
    t = p.type
    s = "%-28s %s" % (p.identifier, t)
    if t == "ENUM":
        items = [i.identifier for i in p.enum_items] if not p.is_enum_flag else [i.identifier for i in p.enum_items]
        s += " (flag set)" if p.is_enum_flag else ""
        s += "  values=%s" % items
    elif t in ("FLOAT", "INT", "BOOLEAN") and getattr(p, "array_length", 0):
        s += " [%d numbers]" % p.array_length
    elif t == "POINTER" and p.fixed_type is not None:
        s += " -> %s" % p.fixed_type.identifier
    elif t == "COLLECTION" and p.fixed_type is not None:
        s += " of %s" % p.fixed_type.identifier
    if t in ("FLOAT", "INT"):
        try:
            s += "  range=[%s, %s]" % (p.hard_min, p.hard_max)
        except Exception:
            pass
    if obj is not None:
        try:
            v = getattr(obj, p.identifier)
            if t in ("FLOAT", "INT", "BOOLEAN", "STRING", "ENUM"):
                v = tuple(v) if hasattr(v, "__len__") and not isinstance(v, (str, set)) else v
                s += "  value=%r" % (v,)
        except Exception:
            pass
    if p.is_readonly:
        s += "  (read-only)"
    return s


def _rna_of(target):
    """Resolve 'bpy.types.X' (a type) or an expression like bpy.context.scene.render (an object)."""
    import bpy  # noqa: F811
    if target.startswith("bpy.types.") and target.count(".") == 2:
        name = target.split(".")[-1]
        t = getattr(bpy.types, name, None)
        if t is None:
            import re
            words = re.findall(r"[A-Z][a-z0-9]+", name) or [name]
            near = [n for n in dir(bpy.types) if words[-1].lower() in n.lower()][:12]
            raise SystemExit("There is no type bpy.types.%s in this Blender. Similar names: %s" % (name, near))
        return t.bl_rna, None
    obj = eval(target, {"bpy": bpy})
    return obj.bl_rna, obj


def _enum_only(target):
    import bpy  # noqa: F811
    head, prop = target.rsplit(".", 1)
    rna, _obj = _rna_of(head)
    p = rna.properties[prop]
    if p.type != "ENUM":
        print("%s is not an enum (it is %s)" % (target, p.type))
        return
    print("%s allowed values: %s" % (target, [i.identifier for i in p.enum_items]))


def _list_props(rna, obj):
    print("PROBE %s  (%s)" % (rna.identifier, rna.name))
    for p in rna.properties:
        if p.identifier == "rna_type":
            continue
        print("  " + _describe_prop(p, obj))


def _node(kind, idname):
    import bpy  # noqa: F811
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    if kind == "node":
        ng = bpy.data.node_groups.new("Comp", "CompositorNodeTree")
        sc.compositing_node_group = ng
        n = ng.nodes.new(idname)
    else:
        m = bpy.data.materials.new("m")
        n = m.node_tree.nodes.new(idname)
    print("PROBE %s" % idname)
    print("  inputs (set them with node.inputs[NAME].default_value):")
    for s in n.inputs:
        dv = ""
        if hasattr(s, "default_value"):
            try:
                v = s.default_value
                dv = " default=%r" % (tuple(v) if hasattr(v, "__len__") and not isinstance(v, str) else v,)
            except Exception:
                pass
            if s.type == "MENU":
                try:
                    dv += " menu=%s" % [i.identifier for i in s.enum_items]
                except Exception:
                    pass
        print("    %-24s %s%s" % (s.name, s.type, dv))
    print("  outputs:")
    for s in n.outputs:
        print("    %-24s %s" % (s.name, s.type))
    print("  properties (set them with setattr(node, NAME, value)):")
    for p in n.bl_rna.properties:
        if p.identifier in ("rna_type", "name", "label", "location", "width", "height", "dimensions", "inputs", "outputs", "internal_links",
                            "parent", "select", "show_options", "show_preview", "hide", "mute", "show_texture", "bl_idname", "bl_label",
                            "bl_description", "bl_icon", "bl_static_type", "bl_width_default", "bl_width_min", "bl_width_max",
                            "bl_height_default", "bl_height_min", "bl_height_max", "type", "color", "use_custom_color", "width_hidden",
                            "location_absolute", "warning_propagation"):
            continue
        print("    " + _describe_prop(p, n))


def inside_main(args):
    import bpy  # noqa: F811
    cmd = args[0] if args else "help"
    arg = args[1] if len(args) > 1 else ""
    if cmd == "engines":
        sc = bpy.context.scene
        print("render engines:", [i.identifier for i in sc.render.bl_rna.properties["engine"].enum_items])
        print("current engine:", sc.render.engine)
    elif cmd == "rna":
        rna, obj = _rna_of(arg)
        _list_props(rna, obj)
    elif cmd == "enum":
        _enum_only(arg)
    elif cmd in ("node", "shadernode"):
        _node(cmd, arg)
    elif cmd in ("modifier", "fx"):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        gp = bpy.data.grease_pencils.new("g")
        ob = bpy.data.objects.new("g", gp)
        bpy.context.scene.collection.objects.link(ob)
        if cmd == "modifier":
            m = ob.modifiers.new("probe", arg)
            _list_props(m.bl_rna, m)
        else:
            m = ob.shader_effects.new("probe", arg)
            _list_props(m.bl_rna, m)
    else:
        print(__doc__)


# ---------------------------------------------------------------- outside: start Blender through blender_run.py
def outside_main(args):
    import subprocess
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import _env
    env, home = _env.find_env()
    proj = _env.project_dir(env, home)
    if not args or args[0] in ("-h", "--help", "help"):
        print(__doc__)
        sys.exit(0)
    cmd = [sys.executable, str(Path(__file__).resolve().parent / "blender_run.py"), "--timeout", "120", str(Path(__file__).resolve()), "--"] + args
    sys.exit(subprocess.run(cmd, cwd=str(proj)).returncode)


if __name__ == "__main__":
    if INSIDE:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
        inside_main(argv)
    else:
        outside_main(sys.argv[1:])
