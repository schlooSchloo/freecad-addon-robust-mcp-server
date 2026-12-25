"""FreeCAD code shared by the STL, 3MF and OBJ exporters.

Shapes are meshed at export time. Mesh objects (``Mesh::Feature``, such as
those made by ``create_mesh_from_shape``) are written facet for facet, so a
mesh that passed ``check_mesh`` is the mesh that ends up in the file.
"""


def build_mesh_export_code(
    file_path: str,
    object_names: list[str] | None,
    doc_name: str | None,
    mesh_tolerance: float,
) -> str:
    """Build the FreeCAD code that writes objects to a mesh file.

    FreeCAD picks the format from the file extension.

    Args:
        file_path: Output path.
        object_names: Objects to export: shapes, mesh objects or both. None
            exports the visible shapes (all shapes without a GUI) and leaves
            mesh objects out, because a part and its mesh are often both
            visible and would be written on top of each other.
        doc_name: Document to export from, or None for the active one.
        mesh_tolerance: Linear deflection (mm) for shapes. Mesh objects are
            never re-meshed.

    Returns:
        Python source for ``bridge.execute_python``.
    """
    return f"""
import Mesh
import MeshPart
import Part

doc = FreeCAD.ActiveDocument if {doc_name!r} is None else FreeCAD.getDocument({doc_name!r})
if doc is None:
    raise ValueError("No document found")

def is_mesh(obj):
    return obj.isDerivedFrom("Mesh::Feature")

def mesh_of(obj):
    if not is_mesh(obj):
        return MeshPart.meshFromShape(obj.Shape, LinearDeflection={mesh_tolerance})
    # addMesh ignores the placement, so apply it to a copy of the facets.
    copy = Mesh.Mesh()
    copy.addMesh(obj.Mesh)
    copy.transform(obj.getGlobalPlacement().toMatrix())
    return copy

names = {object_names!r}
left_out = []
parts = []
if names is None:
    # Without a GUI there is no visibility: take every object.
    for obj in doc.Objects:
        if FreeCAD.GuiUp and not (obj.ViewObject and obj.ViewObject.Visibility):
            continue
        if is_mesh(obj):
            left_out.append(obj.Name)
        elif hasattr(obj, "Shape") and not obj.Shape.isNull():
            parts.append((obj, mesh_of(obj)))
    # Origin planes, axes and sketches have a shape but no triangles.
    parts = [(obj, mesh) for obj, mesh in parts if mesh.CountFacets]
else:
    problems = []
    for name in names:
        obj = doc.getObject(name)
        if obj is None:
            problems.append(repr(name) + " was not found")
        elif not is_mesh(obj) and (not hasattr(obj, "Shape") or obj.Shape.isNull()):
            problems.append(repr(name) + " has no shape or mesh")
        else:
            mesh = mesh_of(obj)
            parts.append((obj, mesh))
            if not mesh.CountFacets:
                problems.append(repr(name) + " has no faces to export")
    if problems:
        raise ValueError("Nothing was exported: " + "; ".join(problems))
if not parts:
    raise ValueError(
        "No exportable objects found"
        + (". Name mesh objects in object_names to export them: " + ", ".join(left_out) if left_out else "")
    )

final_mesh = Mesh.Mesh()
for _obj, mesh in parts:
    final_mesh.addMesh(mesh)

final_mesh.write({file_path!r})

_result_ = {{
    "success": True,
    "path": {file_path!r},
    "object_count": len(parts),
    "mesh_object_count": len([obj for obj, _mesh in parts if is_mesh(obj)]),
    "facet_count": final_mesh.CountFacets,
}}
if left_out:
    _result_["mesh_objects_left_out"] = left_out
"""
