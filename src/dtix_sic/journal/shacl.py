"""SHACL validation for the journal wind-gearbox graph."""

from pathlib import Path

from pyshacl import validate
from rdflib import Graph


SHAPES_PATH = Path(__file__).with_name("shapes") / "wind_gearbox.ttl"


def validate_graph(graph, report_path=None):
    """Validate the journal graph without touching conference SHACL reports."""
    shapes = Graph().parse(SHAPES_PATH, format="turtle")
    conforms, report_graph, report_text = validate(graph, shacl_graph=shapes, inference="none")
    if report_path is not None:
        destination = Path(report_path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(report_graph.serialize(format="turtle"), encoding="utf-8")
    return {"conforms": bool(conforms), "graph": report_graph, "text": report_text}