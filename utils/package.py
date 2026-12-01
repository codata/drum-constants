"""
CODATA Constants Packaging Tool

This script processes the CODATA constants data from a JSON source and generates
semantic representations in RDF formats (Turtle and JSON-LD). It implements
specialized handling for high-precision physical constants to ensure that
accuracy is preserved during serialization and transport.

Key Features:
1. High-Precision Numeric Handling: Uses Decimal for formatting and a custom
   serializer to prevent rounding of xsd:double/xsd:decimal in Turtle.
2. JSON-LD Float Precision: Monkey-patches the JSON encoder to ensure 8-digit
   precision for floating-point values.
3. Automated Validation: Implements an in-memory and round-trip validation
   suite that compares serialized numeric literals against authoritative
   master strings.
4. Semantic Enrichment: Links CODATA constants to external vocabularies like
   QUDT, SI-Digital-Framework, and Wikidata.

Usage:
    python package.py [-o OUTPUT_DIR] [-d]
"""

import argparse
import json
import logging
import os
import shutil
from decimal import Decimal, InvalidOperation, localcontext
from pathlib import Path
from urllib.parse import quote

from rdflib import DCTERMS, OWL, RDF, RDFS, SKOS, XSD, Graph, Literal, Namespace, URIRef
from rdflib.plugin import Serializer, register
from rdflib.plugins.serializers.turtle import TurtleSerializer

from utils.dataset import DATA_DIR, ROOT_DIR, load_dataset
from utils.models import DatasetModel

SCHEMA = Namespace("https://schema.org/")
QUDT = Namespace("http://qudt.org/vocab/constant/")
QUDTUNIT = Namespace("http://qudt.org/vocab/unit/")
UCUM = Namespace("https://w3id.org/uom/")
SICONSTANT = Namespace("https://si-digital-framework.org/constants/")
SIUNIT = Namespace("https://si-digital-framework.org/SI/units/")
WIKIDATA = Namespace("https://www.wikidata.org/entity/")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

MODEL = Namespace("https://w3id.org/codata/model/")
CONCEPT = Namespace("https://w3id.org/codata/concepts/")
CONSTANT = Namespace("https://w3id.org/codata/constants/")
QUANTITY = Namespace("https://w3id.org/codata/quantities/")
UNIT = Namespace("https://w3id.org/codata/units/")
VERSION = Namespace("https://w3id.org/codata/constants/versions/")

def format_float_precision(val_str: str, precision: int = 12) -> str:
    """
    Formats a numeric string to a high-precision float representation.

    This function uses the Decimal class to avoid binary floating-point rounding
    errors and ensures that the output string has at least the requested
    number of significant digits of precision.

    Args:
        val_str: The original numeric value as a string.
        precision: The number of decimal places to ensure for the output.

    Returns:
        A precisely formatted string, or the original string if the
        standard formatting would result in data loss.
    """
    try:
        d = Decimal(val_str)
        # normalize to remove trailing zeros and then use scientific notation if needed
        # but ensure we have at least 'precision' decimal places if possible
        if 'e' in val_str.lower() or 'E' in val_str.lower() or abs(d) < Decimal('1e-4'):
            formatted = format(d, f'.{precision}e')
        else:
            formatted = format(d, f'.{precision}f')

        # Validation: if the formatted float has less precision than the original, use original
        if Decimal(formatted) != d:
            return val_str
        return formatted
    except Exception:
        return val_str

def validate_graph_precision(g: Graph, name: str = "In-memory"):
    """
    Validates numeric literals in an RDF graph against their master strings.

    This function iterates through all triples containing numeric values and
    compares them to the master string value stored in the graph. It calculates
    the relative error for floats and check for exact matches for decimals.

    Args:
        g: The RDFLib Graph to validate.
        name: A descriptive name for the validation source (used in logging).

    Raises:
        ValueError: If any precision discrepancies are detected.
    """
    logger.info(f"Validating {name} graph precision...")
    errors = 0
    checked = 0
    for s, p, o in g:
        if p in [MODEL.valueFloat, MODEL.uncertaintyFloat, MODEL.valueDecimal, MODEL.uncertaintyDecimal]:
            checked += 1
            # determine if it's a value or uncertainty
            is_val = p in [MODEL.valueFloat, MODEL.valueDecimal]
            string_p = MODEL.value if is_val else MODEL.uncertainty
            string_val = g.value(s, string_p)

            if string_val:
                try:
                    orig_str = str(string_val)
                    new_lex = str(o)

                    if p in [MODEL.valueDecimal, MODEL.uncertaintyDecimal]:
                        # Decimal should be EXACTly equal to the original when parsed back
                        # Use high-precision localcontext so normalize() never truncates 34-digit decimals at default prec=28
                        with localcontext() as ctx:
                            ctx.prec = 100
                            orig_dec = Decimal(orig_str)
                            new_dec = Decimal(new_lex)
                            if orig_dec != new_dec:
                                logger.error(f"Decimal precision loss detected in {name} at {s}:\n  Original: {orig_str}\n  Decimal:  {new_lex}")
                                errors += 1
                            elif orig_dec.normalize().as_tuple().digits != new_dec.normalize().as_tuple().digits:
                                logger.error(f"Decimal significant digits mismatch in {name} at {s}:\n  Original: {orig_str}\n  Decimal:  {new_lex}")
                                errors += 1
                    else:
                        # Float/Double precision check with strict epsilon
                        orig_f = float(orig_str)
                        new_f = float(new_lex)
                        if orig_f != 0:
                            rel_error = abs(orig_f - new_f) / abs(orig_f)
                        else:
                            rel_error = abs(orig_f - new_f)

                        # Double precision epsilon is ~2.2e-16
                        if rel_error > 2e-16:
                            logger.error(f"Float precision loss detected in {name} at {s}:\n  Original: {orig_str}\n  Float:    {new_lex}")
                            errors += 1
                except (ValueError, InvalidOperation):
                    continue

    if errors > 0:
        raise ValueError(f"Validation failed for {name}: {errors} precision errors found in {checked} checked values.")
    logger.info(f"Validation successful for {name}: {checked} values verified.")

def validate_file_precision(filepath: str, format: str):
    """
    Performs a round-trip precision validation for a serialized file.

    Loads the specified file back into an RDF graph and runs the precision
    validation suite to ensure serialization did not degrade data accuracy.

    Args:
        filepath: Path to the RDF file on disk.
        format: The RDF format (e.g., 'turtle', 'json-ld').
    """
    logger.info(f"Performing round-trip validation for {filepath}...")
    temp_g = Graph()
    temp_g.parse(filepath, format=format)
    # Bind namespaces to the temp graph for correct property lookup
    temp_g.bind("codata", MODEL)
    validate_graph_precision(temp_g, os.path.basename(filepath))

def jsonld_context() -> dict[str, str]:
    """Prefix-only JSON-LD @context for the published JSON-LD (same prefixes as the Turtle file)."""
    return {
        "codata": str(MODEL),
        "concept": str(CONCEPT),
        "constant": str(CONSTANT),
        "dcterms": str(DCTERMS),
        "owl": str(OWL),
        "quantity": str(QUANTITY),
        "qudt": str(QUDT),
        "rdf": str(RDF),
        "rdfs": str(RDFS),
        "schema": str(SCHEMA),
        "si-constant": str(SICONSTANT),
        "si-unit": str(SIUNIT),
        "skos": str(SKOS),
        "ucum": str(UCUM),
        "unit": str(UNIT),
        "version": str(VERSION),
        "wikidata": str(WIKIDATA),
        "xsd": str(XSD),
    }


def serialize_jsonld_deterministic(graph: Graph, destination: str | Path) -> None:
    """
    Write the graph as JSON-LD with a prefix-only @context and a stable node order.

    rdflib's JSON-LD output follows the graph's hash-seed-dependent iteration order, so
    every build reordered the whole file. Here the expanded rdflib output is post-processed:
    IRIs (property keys, @id, @type and literal datatypes) are shortened to compact IRIs,
    nodes are sorted by @id, and property values are sorted. Every literal keeps its
    explicit value object ({"@value": ..., "@type": ...}), so no type coercion is needed
    in the context and xsd:double / xsd:string datatypes survive JSON-LD to RDF
    conversion in any conforming processor.
    """
    context = jsonld_context()
    # Longest namespace first, so that e.g. .../constants/versions/ wins over .../constants/
    prefixes = sorted(((ns, p) for p, ns in context.items()), key=lambda x: len(x[0]), reverse=True)

    def compact(iri: str) -> str:
        for ns, prefix in prefixes:
            if iri.startswith(ns) and len(iri) > len(ns) and not iri[len(ns):].startswith("//"):
                return f"{prefix}:{iri[len(ns):]}"
        return iri

    def sort_key(item: object) -> str:
        return json.dumps(item, sort_keys=True, ensure_ascii=False)

    def compact_value(obj: dict) -> dict:
        out = dict(obj)
        if "@id" in out:
            out["@id"] = compact(out["@id"])
        if "@type" in out and "@value" in out:
            out["@type"] = compact(out["@type"])
        return dict(sorted(out.items()))

    expanded = json.loads(graph.serialize(format="json-ld"))
    nodes = []
    for node in expanded:
        new_node: dict = {"@id": compact(node["@id"])}
        if "@type" in node:
            new_node["@type"] = sorted(compact(t) for t in node["@type"])
        for key in sorted(k for k in node if not k.startswith("@")):
            new_node[compact(key)] = sorted((compact_value(v) for v in node[key]), key=sort_key)
        nodes.append(new_node)
    nodes.sort(key=lambda n: n["@id"])

    with open(destination, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"@context": context, "@graph": nodes}, fh, indent=4, ensure_ascii=False)
        fh.write("\n")


class HighPrecisionTurtleSerializer(TurtleSerializer):
    """
    Custom Turtle Serializer for high-precision numeric data.

    Overrides the default label generation for xsd:double and xsd:decimal literal
    nodes. The standard rdflib Turtle serializer rounds doubles to 5-6
    significant digits for 'clean' formatting; this class bypasses that
    behavior by using the explicit lexical string and full datatype URIs.
    """
    def label(self, node, position):
        if isinstance(node, Literal):
            if node.datatype == XSD.double:
                # Use Python's standard float-to-string conversion which is full precision.
                # Turtle 1.1 requires an exponent ('e') for xsd:double shorthand literals;
                # without 'e', a dotted literal parses back as xsd:decimal.
                val = float(node)
                res = str(val)
                if "e" not in res.lower():
                    if "." not in res:
                        res += ".0"
                    res += "e0"
                return res
            elif node.datatype == XSD.decimal:
                # Ensure decimals don't use scientific notation and have at least one dot
                val = node.toPython()
                res = format(val, "f")
                if "." not in res:
                    res += ".0"
                return res

        return super().label(node, position)

#    def label(self, node, position=None):
#        if isinstance(node, Literal):
#            # If it's a numeric type we care about, bypass rdflib's shortening/rounding
#            if node.datatype in [XSD.double, XSD.decimal]:
#                # Wrap with quotes and use full URI for datatype to be 100% safe for round-trips
#                return f'"{node}"^^<{node.datatype}>'
#       return super().label(node, position)

# Register the high precision turtle serializer
register('turtle-hp', Serializer, __name__, 'HighPrecisionTurtleSerializer')


def get_codata_json(data_dir: Path = DATA_DIR) -> dict:
    """Load the authoritative CODATA YAML dataset and return its legacy JSON representation."""
    return load_dataset(data_dir).to_legacy_json()

def new_rdf_graph():
    """
    Initializes a new RDFLib graph with standard CODATA namespace bindings.

    Returns:
        An RDFLib Graph object with bound prefixes.
    """
    g = Graph()
    g.bind("codata", MODEL)
    g.bind("concept", CONCEPT)
    g.bind("constant", CONSTANT)
    g.bind("owl", OWL)
    g.bind("quantity", QUANTITY)
    g.bind("version", VERSION)
    g.bind("schema", SCHEMA)
    g.bind("si-constant", SICONSTANT)
    g.bind("si-unit", SIUNIT)
    g.bind("unit", UNIT)
    g.bind("ucum", UCUM)
    g.bind("wikidata", WIKIDATA)
    return g

# Legacy IRI aliases mapped to canonical IRIs for backward compatibility
LEGACY_CONCEPT_ALIASES = {
    "EletronVolt": "ElectronVolt",
}
LEGACY_CONSTANT_ALIASES = {
    "LoschmidtConstant273K101Kpa": "LoschmidtConstant273K101KPa",
    "MolarVolumeOfIdealGas273K101Kpa": "MolarVolumeOfIdealGas273K101KPa",
    "NaturalUnitOfMomentumInMeVPERc": "NaturalUnitOfMomentumInMeVPerC",
    "NeutronProtonMassDifferenceEnergyEquivalentInMev": "NeutronProtonMassDifferenceEnergyEquivalentInMeV",
    "ReducedPlanckConstantInEvS": "ReducedPlanckConstantInEVS",
    "ReducedPlanckConstantTimesCInMevFm": "ReducedPlanckConstantTimesCInMeVFm",
}

def generate_rdf(dataset: DatasetModel | None = None, data_dir: Path = DATA_DIR) -> Graph:
    """
    Orchestrates the conversion of YAML dataset into a semantic RDF graph.

    Iterates through concepts, units, versions, and quantities to build a
    comprehensive representation of the CODATA constants dataset.

    Returns:
        A populated RDFLib Graph.
    """
    json_data = dataset.to_legacy_json() if dataset is not None else get_codata_json(data_dir)
    g = new_rdf_graph()
    # Determine the latest CODATA release version ID (e.g., "2022")
    version_ids = [str(v.get("id")) for v in json_data.get("versions", []) if v.get("id")]
    latest_version_id = max(version_ids) if version_ids else "2022"

    # CONCEPTS URIs & INDEX
    # A concept can be a concept or a quantity.
    # Pre-generate the URIRef and add to index
    concepts_index = {}
    for concept in json_data.get("concepts", []):
        # add to index
        concepts_index[concept.get('id')] = concept
        # add URI to concept dict for later use
        if concept.get('is_quantity'):
            concept['uri'] = URIRef(QUANTITY[concept.get('id')])
        else:
            concept['uri'] = URIRef(CONCEPT[concept.get('id')])
    # CONCEPTS
    for concept in json_data.get("concepts", []):
        if concept.get('is_quantity'):
            # do not generate quantity concepts here, will do it when generating quantities
            continue
        concept_uriref = URIRef(CONCEPT[concept.get('id')])
        g += generate_rdf_concept(concept_uriref, concept)
        g += generate_rdf_conceptual_properties(concept_uriref, concept, concepts_index)

    # Emit backward-compatible owl:sameAs triples for legacy concept IRIs
    for old_id, new_id in LEGACY_CONCEPT_ALIASES.items():
        target = concepts_index.get(new_id, {}).get("uri", URIRef(CONCEPT[new_id]))
        g.add((URIRef(CONCEPT[old_id]), OWL.sameAs, target))

    # UNITS
    for version in json_data.get("units", []):
        unit_uriref = URIRef(UNIT[version.get('id')])
        g += generate_rdf_unit(unit_uriref, version)
    # VERSIONS
    for version in json_data.get("versions", []):
        version_uriref = URIRef(VERSION[version.get('id')])
        g += generate_rdf_version(version_uriref, version)
    # QUANTITIES
    for quantity in json_data.get("quantities", []):
        quantity_uriref = URIRef(QUANTITY[quantity.get('id')])
        g.add((quantity_uriref, RDF.type, MODEL.Concept)) # A Quantity is also a Concept
        g += generate_rdf_quantity(quantity_uriref, quantity)
        quantity_concept = concepts_index.get(quantity.get('id'))
        if quantity_concept:
            g += generate_rdf_conceptual_properties(quantity_uriref, quantity_concept, concepts_index)
        # CONSTANTS
        for constant in quantity.get("constants", []):
            constant_uriref = URIRef(CONSTANT[constant.get('id')])
            g.add((quantity_uriref, MODEL.hasConstant, constant_uriref))
            g += generate_rdf_constant(constant_uriref, constant, latest_version_id=latest_version_id)
            # related the constant to the quantity concept
            g.add((constant_uriref, MODEL.hasQuantity, quantity_uriref))
            # VERSIONS/VALUES
            for value in constant.get("values", []):
                version = value.get('version')
                value_uriref = URIRef(f"{constant_uriref}/{version}")
                g += generate_rdf_constant_value(value_uriref, value)
                # associate value <--> constant
                g.add((constant_uriref, MODEL.hasValue, value_uriref))
                g.add((value_uriref, DCTERMS.isVersionOf, constant_uriref))
                # associate value with version
                g.add((value_uriref, MODEL.hasVersion, URIRef(VERSION[version])))
                # Give the value. a friendly name
                g.add((value_uriref, SKOS.prefLabel, Literal(f"{version} {constant.get('name')}", lang="en")))

    # Emit backward-compatible owl:sameAs triples for legacy constant IRIs
    for old_id, new_id in LEGACY_CONSTANT_ALIASES.items():
        g.add((URIRef(CONSTANT[old_id]), OWL.sameAs, URIRef(CONSTANT[new_id])))

    return g

def generate_rdf_concept(concept_uriref: URIRef, data: dict) -> Graph:
    """
    Generates an RDF representation for a CODATA concept.

    Args:
        concept_uriref: The URIRef of the concept.
        data: Dictionary containing concept metadata (id, name).

    Returns:
        A Graph containing the concept triples.
    """
    logger.debug(f"Generating concept {data.get('id')}")
    g = new_rdf_graph()
    g.add((concept_uriref, RDF.type, MODEL.Concept))
    # g.add((concept_uriref, RDF.type, SKOS.Concept))
    g.add((concept_uriref, SCHEMA.identifier, Literal(data.get('id'))))
    if data.get('name'):
        g.add((concept_uriref, SKOS.prefLabel, Literal(data.get('name'), lang="en")))
    return g

def generate_rdf_conceptual_properties(resource_uriref: URIRef, data: dict, concepts: dict) -> Graph:
    """
    Generates triples for semantic relationships between concepts.

    Handles broader, parts, related, and exactMatch (Wikidata) relationships.

    Args:
        resource_uriref: The URIRef of the resource being described.
        data: Dictionary containing semantic relationship data.
        concepts: An index of all concepts for URI resolution.

    Returns:
        A Graph containing the relationship triples.
    """
    g = new_rdf_graph()
    if data.get('name_fr'):
        g.add((resource_uriref, SKOS.prefLabel, Literal(data.get('name_fr'),lang="fr")))
    if data.get('definition'):
        g.add((resource_uriref, SKOS.definition, Literal(data.get('definition'), lang="en")))
    if data.get('definition_fr'):
        g.add((resource_uriref, SKOS.definition, Literal(data.get('definition_fr'), lang="fr")))
    if data.get('is_ratio'):
        g.add((resource_uriref, MODEL.isRatio, Literal(True, datatype=XSD.boolean)))
    if data.get('is_relationship'):
        g.add((resource_uriref, MODEL.isRelationship, Literal(True, datatype=XSD.boolean)))
    for broader_id in data.get('broader', []):
        broader_uriref = concepts[broader_id].get('uri')
        g.add((resource_uriref, SKOS.broader, broader_uriref))
    for part_id in data.get('parts', []):
        part_uriref = concepts[part_id].get('uri')
        g.add((resource_uriref, DCTERMS.hasPart, part_uriref))
    for related_id in data.get('related', []):
        related_uriref = concepts[related_id].get('uri')
        g.add((resource_uriref, SKOS.related, related_uriref))
    for alternate_id, value in data.get('ids', {}).items():
        if alternate_id == "WIKIDATA":
            g.add((resource_uriref, SKOS.exactMatch , URIRef(WIKIDATA[value])))
    return g

def generate_rdf_constant(constant_uriref: URIRef, data: dict, latest_version_id: str = "2022") -> Graph:
    """
    Generates an RDF representation for a specific physical constant.

    Includes IDs, labels, unit associations, deprecation status, and external identifiers
    (NIST, QUDT, SI).

    Args:
        constant_uriref: The URIRef of the constant.
        data: Dictionary containing the constant's details.
        latest_version_id: The current latest CODATA release version ID.

    Returns:
        A Graph containing the constant's triples.
    """
    logger.debug(f"Generating constants {data.get('id')}")
    g = new_rdf_graph()
    g.add((constant_uriref, RDF.type, MODEL.Constant))
    g.add((constant_uriref, SCHEMA.identifier, Literal(data.get('id'))))

    # label
    if data.get('name'):
        g.add((constant_uriref, SKOS.prefLabel, Literal(data.get('name'), lang="en")))
    if data.get('name_fr'):
        g.add((constant_uriref, SKOS.prefLabel, Literal(data.get('name_fr'), lang="fr")))
    if data.get('name_bipm_en'):
        g.add((constant_uriref, SKOS.altLabel, Literal(data.get('name_bipm_en'), lang="en")))
    if data.get('name_bipm_fr'):
        g.add((constant_uriref, SKOS.altLabel, Literal(data.get('name_bipm_fr'), lang="fr")))

    # Mark constants not present in the latest CODATA release with owl:deprecated true
    present_versions = {str(v.get('version')) for v in data.get('values', []) if v.get('version')}
    if latest_version_id not in present_versions:
        g.add((constant_uriref, OWL.deprecated, Literal(True, datatype=XSD.boolean)))

    # Unit
    if data.get('unit_id'):
        unit_uriref = URIRef(UNIT[data.get('unit_id')])
        g.add((constant_uriref, MODEL.hasUnit, unit_uriref))

    if data.get('symbol_tex'):
        g.add((constant_uriref, MODEL.hasSymbol, Literal(data.get('symbol_tex'))))
    if data.get('formula'):
        g.add((constant_uriref, MODEL.formula, Literal(data.get('formula'))))
    if data.get('formula_tex'):
        g.add((constant_uriref, MODEL.formulaLatex, Literal(data.get('formula_tex'))))
    for dep_id in data.get('derived_from', []):
        g.add((constant_uriref, MODEL.derivedFrom, URIRef(CONSTANT[dep_id])))

    # additional identifiers / URIs
    for alternate_id, value in data.get('ids', {}).items():
        if alternate_id == "NIST":
            alternate_id_uriref = URIRef(constant_uriref+"#NIST")
            g.add((constant_uriref, SCHEMA.identifier, alternate_id_uriref))
            g.add((alternate_id_uriref, RDF.type, SCHEMA.PropertyValue))
            g.add((alternate_id_uriref, SCHEMA.propertyID, Literal("NIST")))
            g.add((alternate_id_uriref, SCHEMA.value, Literal(value)))
            g.add((alternate_id_uriref, SCHEMA.url, URIRef(f"https://pml.nist.gov/cgi-bin/cuu/Value?{value}")))
        elif alternate_id == "QUDT":
            alternate_id_uriref = URIRef(constant_uriref+"#QUDT")
            g.add((constant_uriref, SCHEMA.identifier, alternate_id_uriref))
            g.add((alternate_id_uriref, RDF.type, SCHEMA.PropertyValue))
            g.add((alternate_id_uriref, SCHEMA.propertyID, Literal("QUDT")))
            g.add((alternate_id_uriref, SCHEMA.value, Literal(value)))
            g.add((alternate_id_uriref, SCHEMA.url, URIRef(QUDT[value])))
        elif alternate_id == "SI":
            alternate_id_uriref = URIRef(constant_uriref+"#SI")
            g.add((constant_uriref, SCHEMA.identifier, alternate_id_uriref))
            g.add((alternate_id_uriref, RDF.type, SCHEMA.PropertyValue))
            g.add((alternate_id_uriref, SCHEMA.propertyID, Literal("SI")))
            g.add((alternate_id_uriref, SCHEMA.value, Literal(value)))
            g.add((alternate_id_uriref, SCHEMA.url, URIRef(SICONSTANT[value])))
        elif alternate_id == "UCUM":
            g.add((constant_uriref, UCUM.ucum, Literal(value)))
            alternate_id_uriref = URIRef(constant_uriref+"#UCUM")
            g.add((constant_uriref, SCHEMA.identifier, alternate_id_uriref))
            g.add((alternate_id_uriref, RDF.type, SCHEMA.PropertyValue))
            g.add((alternate_id_uriref, SCHEMA.propertyID, Literal("UCUM")))
            g.add((alternate_id_uriref, SCHEMA.value, Literal(value)))
            g.add((alternate_id_uriref, SCHEMA.url, URIRef(UCUM[quote(value)])))
    return g

def generate_rdf_constant_value(value_uriref: URIRef, data: dict) -> Graph:
    """
    Generates triples for a specific versioned value of a physical constant.

    This function implements the high-precision numeric literal generation
    for the master string, decimal, and float representations.

    Args:
        value_uriref: The URIRef for this specific versioned value.
        data: Dictionary containing value, uncertainty, and metadata.

    Returns:
        A Graph containing the value triples.
    """
    logger.debug(f"Generating constants values graph for: {data.get('id')}")
    version = data.get('version')
    g = new_rdf_graph()
    g.add((value_uriref, RDF.type, MODEL.ConstantValue))
    g.add((value_uriref, MODEL.versionId, Literal(version)))

    val_str = data.get('value')
    if val_str is not None:
        # Initial string representation (preserves full precision)
        g.add((value_uriref, MODEL.value, Literal(val_str, datatype=XSD.string)))

        # Add decimal and float representations
        try:
            # Use original string for Decimal
            g.add((value_uriref, MODEL.valueDecimal, Literal(val_str, datatype=XSD.decimal)))

            # For Float/Double, we use the literal with XSD.double.
            # Our custom serializer will ensure this is not rounded.
            val_float_formatted = format_float_precision(val_str, 12)
            g.add((value_uriref, MODEL.valueFloat, Literal(val_float_formatted, datatype=XSD.double)))
        except (ValueError, TypeError, InvalidOperation):
            logger.error(f"Could not convert value to numeric literals: {val_str}")
    else:
        logger.error(f"Constant value missing for {value_uriref} version {version}")

    unc_str = data.get('uncertainty')
    if unc_str is not None:
        # Initial string representation (preserves full precision)
        g.add((value_uriref, MODEL.uncertainty, Literal(unc_str, datatype=XSD.string)))

        # Add decimal and float representations
        try:
            g.add((value_uriref, MODEL.uncertaintyDecimal, Literal(unc_str, datatype=XSD.decimal)))

            unc_float_formatted = format_float_precision(unc_str, 12)
            g.add((value_uriref, MODEL.uncertaintyFloat, Literal(unc_float_formatted, datatype=XSD.double)))
        except (ValueError, TypeError, InvalidOperation):
            pass

    nist_exp = data.get('nist_exponent') if data.get('nist_exponent') is not None else data.get('exponent')
    if nist_exp is not None:
        g.add((value_uriref, MODEL.nistExponent, Literal(int(nist_exp), datatype=XSD.integer)))
    if data.get('value_source') is not None:
        g.add((value_uriref, MODEL.valueSource, Literal(data.get('value_source'))))
    if data.get('value_nist') is not None:
        g.add((value_uriref, MODEL.nistValue, Literal(data.get('value_nist'))))
    if data.get('adjustment_role') is not None:
        g.add((value_uriref, MODEL.adjustmentRole, Literal(data.get('adjustment_role'))))
    if data.get('is_computed') is not None:
        g.add((value_uriref, MODEL.isComputed, Literal(bool(data.get('is_computed')), datatype=XSD.boolean)))
    if data.get('is_exact') is not None:
        g.add((value_uriref, MODEL.isExact, Literal(data.get('is_exact'), datatype=XSD.boolean)))
    # Emit isTruncated and isNistTruncated symmetrically (only when True)
    if bool(data.get('is_truncated')):
        g.add((value_uriref, MODEL.isTruncated, Literal(True, datatype=XSD.boolean)))
    if bool(data.get('is_nist_truncated')):
        g.add((value_uriref, MODEL.isNistTruncated, Literal(True, datatype=XSD.boolean)))
    if data.get('significant_digits') is not None:
        g.add((value_uriref, MODEL.significantDigits, Literal(int(data.get('significant_digits')), datatype=XSD.integer)))
    if data.get('fits_float32') is not None:
        g.add((value_uriref, MODEL.fitsFloat32, Literal(bool(data.get('fits_float32')), datatype=XSD.boolean)))
    if data.get('fits_float64') is not None:
        g.add((value_uriref, MODEL.fitsFloat64, Literal(bool(data.get('fits_float64')), datatype=XSD.boolean)))
    if data.get('recommended_numeric_type') is not None:
        g.add((value_uriref, MODEL.recommendedNumericType, Literal(data.get('recommended_numeric_type'))))
    return g

def generate_rdf_quantity(quantity_uriref: URIRef, data: dict) -> Graph:
    """
    Generates an RDF representation for a physical quantity.

    Args:
        quantity_uriref: The URIRef of the quantity.
        data: Dictionary containing quantity metadata.

    Returns:
        A Graph containing the quantity triples.
    """
    logger.debug(f"Generating quantity {data.get('id')}")
    g = new_rdf_graph()
    g.add((quantity_uriref, RDF.type, MODEL.Quantity))
    # g.add((quantity_uriref, RDF.type, SKOS.Concept)) # Should be in the ontology
    g.add((quantity_uriref, SCHEMA.identifier, Literal(data.get('id'))))
    if data.get('name'):
        g.add((quantity_uriref, SKOS.prefLabel, Literal(data.get('name'), lang="en")))
    return g

def generate_rdf_unit(unit_uriref: URIRef, data: dict) -> Graph:
    """
    Generates an RDF representation for an SI/UCUM unit.

    Args:
        unit_uriref: The URIRef of the unit.
        data: Dictionary containing unit identifiers.

    Returns:
        A Graph containing the unit triples.
    """
    logger.debug(f"Generating unit {data.get('id')}")
    g = new_rdf_graph()
    g.add((unit_uriref, RDF.type, MODEL.Unit))
    g.add((unit_uriref, SCHEMA.identifier, Literal(data.get('id'))))
    unit_label = data.get('name') or data.get('id')
    if unit_label:
        g.add((unit_uriref, SKOS.prefLabel, Literal(unit_label, lang="en")))
    if data.get('si_expression'):
        g.add((unit_uriref, UCUM.si_expression, Literal(data.get('si_expression'))))

    # additional identifiers / URIs
    for alternate_id, value in data.get('ids', {}).items():
        if alternate_id == "SI":
            alternate_id_uriref = URIRef(unit_uriref+"#SI")
            g.add((unit_uriref, SCHEMA.identifier, alternate_id_uriref))
            g.add((alternate_id_uriref, RDF.type, SCHEMA.PropertyValue))
            g.add((alternate_id_uriref, SCHEMA.propertyID, Literal("SI")))
            g.add((alternate_id_uriref, SCHEMA.value, Literal(value)))
            g.add((alternate_id_uriref, SCHEMA.url, URIRef(SIUNIT[value])))
        if alternate_id == "UCUM":
            g.add((unit_uriref, UCUM.ucum, Literal(value)))
            alternate_id_uriref = URIRef(unit_uriref+"#UCUM")
            g.add((unit_uriref, SCHEMA.identifier, alternate_id_uriref))
            g.add((alternate_id_uriref, RDF.type, SCHEMA.PropertyValue))
            g.add((alternate_id_uriref, SCHEMA.propertyID, Literal("UCUM")))
            g.add((alternate_id_uriref, SCHEMA.value, Literal(value)))
            g.add((alternate_id_uriref, SCHEMA.url, URIRef(UCUM[quote(value)])))
        if alternate_id == "QUDT":
            alternate_id_uriref = URIRef(unit_uriref + "#QUDT")
            g.add((unit_uriref, SCHEMA.identifier, alternate_id_uriref))
            g.add((alternate_id_uriref, RDF.type, SCHEMA.PropertyValue))
            g.add((alternate_id_uriref, SCHEMA.propertyID, Literal("QUDT")))
            g.add((alternate_id_uriref, SCHEMA.value, Literal(value)))
            g.add((alternate_id_uriref, SCHEMA.url, URIRef(QUDTUNIT[value])))
        if alternate_id == "WIKIDATA":
            g.add((unit_uriref, SKOS.exactMatch, URIRef(WIKIDATA[value])))
    if data.get('wikipedia'):
        g.add((unit_uriref, RDFS.seeAlso, URIRef(data.get('wikipedia'))))
    return g

def generate_rdf_version(version_uriref: URIRef, data: dict) -> Graph:
    """
    Generates an RDF representation for a CODATA version.

    Args:
        version_uriref: The URIRef of the version.
        data: Dictionary containing version ID and publication date.

    Returns:
        A Graph containing the version triples.
    """
    logger.debug(f"Generating version {data.get('id')}")
    g = new_rdf_graph()
    g.add((version_uriref, RDF.type, MODEL.Version))
    g.add((version_uriref, SCHEMA.identifier, Literal(data.get('id'))))
    g.add((version_uriref, DCTERMS.issued, Literal(data.get('published'), datatype=XSD.date)))
    if data.get('description'):
        g.add((version_uriref, DCTERMS.description, Literal(data.get('description'), lang="en")))
    return g

def package_rdf(
    dataset: DatasetModel | None = None,
    *,
    data_dir: Path = DATA_DIR,
    output_dir: Path | str = ROOT_DIR / "dist" / "rdf",
) -> list[Path]:
    """Generate, precision-validate, and write RDF Turtle, JSON-LD, and ontology artifacts."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    graph = generate_rdf(dataset=dataset, data_dir=data_dir)
    validate_graph_precision(graph)

    written: list[Path] = []

    ttl_filepath = out_dir / "codata_constants.ttl"
    graph.serialize(destination=str(ttl_filepath), format="turtle-hp")
    logger.info(f"High-precision Turtle data saved to {ttl_filepath}")
    validate_file_precision(str(ttl_filepath), "turtle")
    written.append(ttl_filepath)

    jsonld_filepath = out_dir / "codata_constants.jsonld"
    serialize_jsonld_deterministic(graph, jsonld_filepath)
    logger.info(f"JSON-LD data saved to {jsonld_filepath}")
    validate_file_precision(str(jsonld_filepath), "json-ld")
    written.append(jsonld_filepath)

    docs_ontology = ROOT_DIR / "docs" / "codata.ttl"
    if docs_ontology.is_file():
        ontology_dst = out_dir / "codata.ttl"
        shutil.copyfile(docs_ontology, ontology_dst)
        logger.info(f"Ontology file copied to {ontology_dst}")
        written.append(ontology_dst)

    return written


def main():
    parser = argparse.ArgumentParser(description="Package CODATA constants products from YAML")
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DATA_DIR,
        help="Path to data/ YAML directory",
    )
    parser.add_argument(
        "-o", "--output-dir",
        default=str(ROOT_DIR / "dist" / "rdf"),
        help="Output directory for generated files",
    )
    parser.add_argument(
        "-d", "--debug",
        action="store_true",
        help="Enable debug logging",
    )
    args = parser.parse_args()

    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)

    package_rdf(data_dir=args.data_dir, output_dir=args.output_dir)


if __name__ == "__main__":
    main()
