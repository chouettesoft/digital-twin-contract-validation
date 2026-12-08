"""Actual pySHACL execution and report persistence."""

from pathlib import Path

from pyshacl import validate
from rdflib import Graph


SHAPES_DIR = Path(__file__).with_name("shapes")


def validate_shacl(graph, profile, report_path=None):
    """Execute pySHACL and optionally save its complete validation report."""
    shape_name = "bpoc_rul_shapes.ttl" if profile == "rul" else "bpoc_energy_shapes.ttl"
    shapes = Graph().parse(SHAPES_DIR / shape_name, format="turtle")
    conforms, report_graph, report_text = validate(graph, shacl_graph=shapes, inference="none")
    if report_path is not None:
        destination = Path(report_path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(report_graph.serialize(format="turtle"), encoding="utf-8")
    return {"conforms": bool(conforms), "graph": report_graph, "text": report_text}