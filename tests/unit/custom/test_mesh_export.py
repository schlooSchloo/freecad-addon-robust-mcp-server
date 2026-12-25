"""Run the mesh export code against stand-ins for FreeCAD's modules."""

import sys
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock

import pytest

from freecad_mcp.tools.mesh_export import build_mesh_export_code


class _Obj(SimpleNamespace):
    """A document object: a mesh if it has ``Mesh``, a shape if ``Shape``."""

    def isDerivedFrom(self, type_id: str) -> bool:
        """Mirror FreeCAD's type check."""
        return type_id == "Mesh::Feature" and hasattr(self, "Mesh")

    def getGlobalPlacement(self) -> Any:
        """Return a placement whose matrix names this object."""
        return SimpleNamespace(toMatrix=lambda: f"matrix of {self.Name}")


def _shape(
    name: str, *, visible: bool = True, null: bool = False, facets: int = 12
) -> _Obj:
    return _Obj(
        Name=name,
        Shape=SimpleNamespace(isNull=lambda: null, facets=facets),
        ViewObject=SimpleNamespace(Visibility=visible),
    )


def _mesh(name: str, *, visible: bool = True, facets: int = 7) -> _Obj:
    return _Obj(
        Name=name,
        Mesh=SimpleNamespace(CountFacets=facets),
        ViewObject=SimpleNamespace(Visibility=visible),
    )


@pytest.fixture
def run(monkeypatch: pytest.MonkeyPatch) -> Any:
    """Return a function that runs the export code on some objects."""

    def _run(
        objects: list[_Obj], names: list[str] | None, *, gui: bool = True
    ) -> SimpleNamespace:
        made: list[MagicMock] = []

        def new_mesh() -> MagicMock:
            mesh = MagicMock(CountFacets=0)

            def add_mesh(other: Any) -> None:
                mesh.CountFacets += other.CountFacets

            mesh.addMesh.side_effect = add_mesh
            made.append(mesh)
            return mesh

        mesh_part = MagicMock()
        mesh_part.meshFromShape.side_effect = lambda shape, **_kwargs: SimpleNamespace(
            CountFacets=shape.facets
        )
        monkeypatch.setitem(sys.modules, "Mesh", SimpleNamespace(Mesh=new_mesh))
        monkeypatch.setitem(sys.modules, "MeshPart", mesh_part)
        monkeypatch.setitem(sys.modules, "Part", MagicMock())
        by_name = {obj.Name: obj for obj in objects}
        app = SimpleNamespace(
            GuiUp=gui,
            ActiveDocument=SimpleNamespace(Objects=objects, getObject=by_name.get),
        )
        scope: dict[str, Any] = {"FreeCAD": app}
        code = build_mesh_export_code("/out/part.stl", names, None, 0.25)
        error = None
        try:
            exec(code, scope)  # noqa: S102
        except ValueError as raised:
            error = str(raised)
        return SimpleNamespace(
            result=scope.get("_result_"),
            error=error,
            meshes=made,
            mesh_shape=mesh_part.meshFromShape,
        )

    return _run


def test_named_mesh_is_copied_placed_and_not_remeshed(run):
    ball = _mesh("Ball_mesh")
    outcome = run([ball], ["Ball_mesh"])

    outcome.mesh_shape.assert_not_called()
    copy, final = outcome.meshes
    copy.addMesh.assert_called_once_with(ball.Mesh)
    copy.transform.assert_called_once_with("matrix of Ball_mesh")
    final.addMesh.assert_called_once_with(copy)
    final.write.assert_called_once_with("/out/part.stl")
    assert outcome.result["mesh_object_count"] == 1
    assert outcome.result["facet_count"] == 7
    assert "mesh_objects_left_out" not in outcome.result


def test_named_shape_is_meshed_at_the_tolerance(run):
    box = _shape("Box")
    outcome = run([box, _mesh("Box_mesh")], ["Box"])

    outcome.mesh_shape.assert_called_once_with(box.Shape, LinearDeflection=0.25)
    assert outcome.result["object_count"] == 1
    assert outcome.result["mesh_object_count"] == 0


@pytest.mark.parametrize(
    ("gui", "shapes", "left_out"),
    [(True, 1, ["Mesh"]), (False, 2, ["Mesh", "HiddenMesh"])],
)
def test_without_names_only_shapes_are_exported(run, gui, shapes, left_out):
    objects = [
        _shape("Box"),
        _shape("Hidden", visible=False),
        _shape("XY_Plane", facets=0),
        _mesh("Mesh"),
        _mesh("HiddenMesh", visible=False),
    ]
    outcome = run(objects, None, gui=gui)

    assert outcome.result["object_count"] == shapes
    assert outcome.result["mesh_objects_left_out"] == left_out


def test_only_meshes_without_names_says_how_to_export_them(run):
    outcome = run([_mesh("Scan")], None)

    assert "Name mesh objects in object_names" in outcome.error
    assert "Scan" in outcome.error


def test_every_unusable_name_is_reported_and_nothing_is_written(run):
    objects = [
        _shape("Box"),
        _mesh("Empty", facets=0),
        _shape("Null", null=True),
        _shape("Sketch", facets=0),
        _Obj(Name="Group"),
    ]
    outcome = run(objects, ["Box", "Gone", "Empty", "Null", "Sketch", "Group"])

    assert outcome.result is None
    for mesh in outcome.meshes:
        mesh.write.assert_not_called()
    for part in (
        "'Gone' was not found",
        "'Empty' has no faces to export",
        "'Sketch' has no faces to export",
        "'Null' has no shape or mesh",
        "'Group' has no shape or mesh",
    ):
        assert part in outcome.error
