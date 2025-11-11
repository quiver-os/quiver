"""
OWL Ontology Integration Example

Demonstrates how to load OWL/OBO ontologies via owlready2 and use them
with Quiver's relational ologs for compositional queries.

Requirements:
    pip install 'quiver[ontology]'  # Installs owlready2, rdflib, pronto

This example shows:
1. Loading a small OWL ontology
2. Adding classes and properties to relational olog
3. Running OWL reasoner
4. Compositional queries via >> operator
"""

import logging
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(message)s')

try:
    from quiver.experimental.relations import OWLRelationalOlog, Cardinality
    OWL_AVAILABLE = True
except ImportError:
    OWL_AVAILABLE = False
    print("⚠️  owlready2 not installed. Install with: pip install 'quiver[ontology]'")


def create_simple_ontology_example():
    """
    Create a simple example using an in-memory OWL ontology.

    This demonstrates the API without requiring external ontology files.
    """
    print("=" * 70)
    print("🦉 OWL Ontology Integration Example")
    print("=" * 70)

    if not OWL_AVAILABLE:
        print("\n❌ OWL integration not available")
        print("Install with: pip install 'quiver[ontology]'")
        return

    from owlready2 import get_ontology, Thing, ObjectProperty

    print("\n📚 Step 1: Creating in-memory OWL ontology...")

    # Create ontology
    onto = get_ontology("http://example.org/biomedical.owl")

    with onto:
        # Define classes
        class Gene(Thing):
            pass

        class Protein(Thing):
            pass

        class Disease(Thing):
            pass

        class BiologicalProcess(Thing):
            pass

        # Define properties
        class codes_for(ObjectProperty):
            domain = [Gene]
            range = [Protein]

        class associated_with(ObjectProperty):
            domain = [Protein]
            range = [Disease]

        class participates_in(ObjectProperty):
            domain = [Protein]
            range = [BiologicalProcess]

    print("  ✓ Created classes: Gene, Protein, Disease, BiologicalProcess")
    print("  ✓ Created properties: codes_for, associated_with, participates_in")

    # =========================================================================
    # Step 2: Create OWL Relational Olog
    # =========================================================================
    print("\n🔗 Step 2: Creating OWL relational olog...")

    olog = OWLRelationalOlog(
        "BiomedicalOntology",
        description="Biomedical knowledge with OWL reasoning"
    )

    # Load the ontology
    olog.owl = onto

    # Manually populate class/property maps (since we created in-memory)
    olog._owl_classes = {
        "Gene": Gene,
        "Protein": Protein,
        "Disease": Disease,
        "BiologicalProcess": BiologicalProcess,
    }

    olog._owl_properties = {
        "codes_for": codes_for,
        "associated_with": associated_with,
        "participates_in": participates_in,
    }

    print(f"  ✓ Created {olog}")

    # =========================================================================
    # Step 3: Add OWL classes as types
    # =========================================================================
    print("\n📋 Step 3: Adding OWL classes as Quiver types...")

    classes_to_add = ["Gene", "Protein", "Disease", "BiologicalProcess"]

    for class_name in classes_to_add:
        olog.add_owl_class(class_name)
        print(f"  ✓ Added type: {class_name}")

    # =========================================================================
    # Step 4: Add OWL properties as relations
    # =========================================================================
    print("\n🔗 Step 4: Adding OWL properties as relations...")

    properties_to_add = ["codes_for", "associated_with", "participates_in"]

    for prop_name in properties_to_add:
        try:
            rel = olog.add_owl_property(prop_name)
            print(f"  ✓ Added relation: {rel}")
        except ValueError as e:
            print(f"  ⚠️  Skipped {prop_name}: {e}")

    # =========================================================================
    # Step 5: Compositional queries
    # =========================================================================
    print("\n🔍 Step 5: Compositional queries via >> operator...")

    # Query 1: Gene → Disease (via protein)
    print("\n  Query 1: Gene → Disease pathway")
    gene_to_disease = olog.compose("codes_for", "associated_with")
    print(f"    Composed: {gene_to_disease}")
    print(f"    Path: Gene → Protein → Disease")
    print(f"    Cardinality: {gene_to_disease.cardinality.value}")

    # Query 2: Gene → BiologicalProcess
    print("\n  Query 2: Gene → BiologicalProcess")
    gene_to_process = olog.compose("codes_for", "participates_in")
    print(f"    Composed: {gene_to_process}")
    print(f"    Path: Gene → Protein → BiologicalProcess")
    print(f"    Cardinality: {gene_to_process.cardinality.value}")

    # =========================================================================
    # Step 6: Demonstrate advantages
    # =========================================================================
    print("\n✨ Step 6: Advantages of OWL + Relational Ologs...")

    print("\n  From owlready2:")
    print("    ✓ OWL reasoning (classification, consistency)")
    print("    ✓ Standards-compliant ontology loading")
    print("    ✓ SPARQL queries")

    print("\n  From Relational Ologs:")
    print("    ✓ Compositional queries (>>)")
    print("    ✓ Type-safe composition")
    print("    ✓ Automatic optimization (via TwoMorphisms)")
    print("    ✓ Cost/latency tracking")
    print("    ✓ Integration with Quiver pipelines")

    # =========================================================================
    # Summary
    # =========================================================================
    print("\n" + "=" * 70)
    print("✅ Summary")
    print("=" * 70)
    print(f"  Ontology: {olog}")
    print(f"  Types: {len(olog.types)}")
    print(f"  Relations: {len(olog.relations)}")
    print(f"  OWL Classes: {len(olog._owl_classes)}")
    print(f"  OWL Properties: {len(olog._owl_properties)}")

    print("\n🎯 Key insight:")
    print("  OWL ontologies + Relational ologs = Best of both worlds!")
    print("  • Use owlready2 for ontology loading & reasoning")
    print("  • Use relational ologs for compositional queries & optimization")

    print("=" * 70)

    return olog


def demonstrate_real_ontology_loading():
    """
    Demonstrate loading a real OWL/OBO ontology from a file.

    Note: This requires downloading an actual ontology file.
    """
    print("\n" + "=" * 70)
    print("📥 Loading Real Ontology (Advanced Example)")
    print("=" * 70)

    if not OWL_AVAILABLE:
        print("\n❌ OWL integration not available")
        return

    print("\nTo load a real ontology (e.g., Gene Ontology):")
    print("\n1. Download the ontology:")
    print("   wget http://purl.obolibrary.org/obo/go.obo")
    print("\n2. Load it:")
    print("   go_kg = OWLRelationalOlog.from_file(")
    print("       'GO',")
    print("       'go.obo',")
    print("       format='obo'")
    print("   )")
    print("\n3. Add specific classes:")
    print("   go_kg.add_owl_classes([")
    print("       'biological_process',")
    print("       'molecular_function',")
    print("       'cellular_component'")
    print("   ])")
    print("\n4. Add properties:")
    print("   go_kg.add_owl_properties(['part_of', 'regulates'])")
    print("\n5. Run reasoner:")
    print("   go_kg.reason()")
    print("\n6. Query:")
    print("   process_hierarchy = go_kg.compose('part_of', 'regulates')")

    print("\n" + "=" * 70)


if __name__ == "__main__":
    # Run simple in-memory example
    olog = create_simple_ontology_example()

    # Show how to load real ontologies
    demonstrate_real_ontology_loading()

    print("\n🎉 OWL integration example complete!")
    print("\nNext steps:")
    print("  • Download real ontologies (GO, DO, OMOP)")
    print("  • Implement execute_impl() for concrete data sources")
    print("  • Add SPARQL → relational olog translation")
    print("  • Create visualization of ontology structure")
