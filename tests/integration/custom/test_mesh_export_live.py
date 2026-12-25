"""STL, 3MF and OBJ export of mesh objects, checked by reading the files back."""

from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest

from freecad_mcp.bridge.xmlrpc import XmlRpcBridge
from freecad_mcp.tools.custom.mesh import register_mesh_tools
from freecad_mcp.tools.export import register_export_tools
from tests.integration.auth_support import integration_credentials

pytestmark = pytest.mark.integration

FORMATS = ["stl", "3mf", "obj"]

_SETUP = """
import FreeCAD
import Mesh
import MeshPart
import Part

doc = FreeCAD.newDocument({doc_name!r})
doc.addObject("Part::Sphere", "Ball").Radius = 5
cube = doc.addObject("Part::Box", "Cube")
cube.Placement.Base = FreeCAD.Vector(50, 0, 0)
# A 10 mm cube mesh, turned and moved, inside a container that is also moved.
moved = doc.addObject("Mesh::Feature", "Moved")
moved.Mesh = MeshPart.meshFromShape(Part.makeBox(10, 10, 10), LinearDeflection=0.1)
moved.Placement = FreeCAD.Placement(
    FreeCAD.Vector(10, 20, 30), FreeCAD.Rotation(FreeCAD.Vector(0, 0, 1), 90)
)
holder = doc.addObject("App::Part", "Holder")
holder.Placement.Base = FreeCAD.Vector(0, 100, 0)
holder.addObject(moved)
doc.addObject("Mesh::Feature", "EmptyMesh")
doc.addObject("App::FeaturePython", "NoGeometry")
doc.addObject("Part::Line", "Wire")
doc.recompute()
_result_ = True
"""

_READ = """
import Mesh
m = Mesh.Mesh({path!r})
b = m.BoundBox
_result_ = {{
    "facets": m.CountFacets,
    "min": [round(v, 3) for v in (b.XMin, b.YMin, b.ZMin)],
    "max": [round(v, 3) for v in (b.XMax, b.YMax, b.ZMax)],
    "volume": m.Volume,
}}
"""


@pytest.fixture
async def export_doc(
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncIterator[tuple[XmlRpcBridge, str, dict[str, Any]]]:
    """Fixture document, bridge, and the registered tool functions.

    Nobody can approve a file operation in a headless FreeCAD, so these tests
    use the documented setting that skips the approval.
    """
    monkeypatch.setenv("FREECAD_ALLOW_UNREVIEWED_FILE_OPERATIONS", "true")
    doc_name = f"McpMeshExport_{uuid4().hex}"
    bridge = XmlRpcBridge(**integration_credentials())
    await bridge.connect()
    tools: dict[str, Any] = {}

    class _Mcp:
        def tool(self, **_kwargs: Any) -> Any:
            return lambda func: tools.setdefault(func.__name__, func)

    async def get_bridge() -> XmlRpcBridge:
        return bridge

    register_mesh_tools(_Mcp(), get_bridge)
    register_export_tools(_Mcp(), get_bridge)
    try:
        setup = await bridge.execute_python(_SETUP.format(doc_name=doc_name))
        assert setup.success, setup.error_traceback or setup.stderr
        yield bridge, doc_name, tools
    finally:
        try:
            await bridge.execute_python(
                f"FreeCAD.closeDocument({doc_name!r})\n_result_ = True"
            )
        finally:
            await bridge.disconnect()


async def _read(bridge: XmlRpcBridge, path: Path) -> dict[str, Any]:
    result = await bridge.execute_python(_READ.format(path=str(path)))
    assert result.success, result.error_traceback
    return result.result


@pytest.mark.parametrize("fmt", FORMATS)
async def test_checked_mesh_is_the_mesh_in_the_file(export_doc, tmp_path, fmt):
    """The file holds the fine mesh, not a new one at the default tolerance."""
    bridge, doc, tools = export_doc
    fine = await tools["create_mesh_from_shape"](
        "Ball", linear_deflection=0.01, doc_name=doc
    )
    checked = await tools["check_mesh"](fine["mesh"], doc_name=doc)
    path = tmp_path / f"ball.{fmt}"

    result = await tools[f"export_{fmt}"](str(path), [fine["mesh"]], doc)

    written = await _read(bridge, path)
    assert written["facets"] == fine["facets"] == result["facet_count"]
    assert result["mesh_object_count"] == 1
    assert written["volume"] == pytest.approx(checked["signed_volume_mm3"], rel=1e-4)
    coarse = await tools[f"export_{fmt}"](str(path), ["Ball"], doc)
    assert coarse["facet_count"] < fine["facets"]
    assert coarse["mesh_object_count"] == 0


@pytest.mark.parametrize("fmt", FORMATS)
async def test_mesh_keeps_its_global_position(export_doc, tmp_path, fmt):
    """Alone or with a shape, the mesh is written where it appears."""
    bridge, doc, tools = export_doc
    path = tmp_path / f"out.{fmt}"

    await tools[f"export_{fmt}"](str(path), ["Moved"], doc)
    alone = await _read(bridge, path)
    assert (alone["min"], alone["max"]) == ([0, 120, 30], [10, 130, 40])
    assert alone["volume"] == pytest.approx(1000, abs=1e-2)

    result = await tools[f"export_{fmt}"](str(path), ["Cube", "Moved"], doc)
    both = await _read(bridge, path)
    assert (both["min"], both["max"]) == ([0, 0, 0], [60, 130, 40])
    assert result["object_count"] == 2
    assert result["facet_count"] == both["facets"] == 24


async def test_unnamed_export_leaves_meshes_out_and_says_so(export_doc, tmp_path):
    """A part and its mesh must not both be written by default."""
    _, doc, tools = export_doc
    result = await tools["export_stl"](str(tmp_path / "all.stl"), None, doc)
    assert result["object_count"] == 2
    assert result["mesh_object_count"] == 0
    assert "Moved" in result["mesh_objects_left_out"]


@pytest.mark.parametrize(
    ("name", "message"),
    [
        ("Missing", "'Missing' was not found"),
        ("EmptyMesh", "'EmptyMesh' has no faces to export"),
        ("Wire", "'Wire' has no faces to export"),
        ("NoGeometry", "'NoGeometry' has no shape or mesh"),
    ],
)
async def test_unusable_name_writes_nothing(export_doc, tmp_path, name, message):
    """One bad name fails the export instead of dropping that part."""
    _, doc, tools = export_doc
    path = tmp_path / "bad.stl"
    with pytest.raises(ValueError, match=message):
        await tools["export_stl"](str(path), ["Cube", name], doc)
    assert not path.exists()
