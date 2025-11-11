"""
Biomedical Knowledge Graph Example

Demonstrates how bicategories of relations enable complex biomedical queries
that would be awkward or impossible with pure functional morphisms.

This example creates a relational olog representing:
- Genes (from Gene Ontology)
- Proteins (from UniProt)
- Diseases (from Disease Ontology)
- Drugs (from DrugBank)

And their many-to-many relationships.
"""

from quiver.experimental.relations import (
    RelationalOlog,
    Cardinality,
    FrobeniusStructure,
)


def create_biomedical_kg():
    """
    Create a biomedical knowledge graph using relational ologs.

    Returns:
        RelationalOlog representing biomedical knowledge
    """
    print("=" * 70)
    print("🧬 Biomedical Knowledge Graph - Relational Olog Example")
    print("=" * 70)

    # Create the olog
    bio_kg = RelationalOlog(
        "BiomedicalKG",
        description="Biomedical knowledge graph for precision medicine"
    )

    # =========================================================================
    # STEP 1: Add types from ontologies
    # =========================================================================
    print("\n📋 Step 1: Adding ontological types...")

    bio_kg.add_type(
        "Gene",
        dict,
        uri="http://purl.obolibrary.org/obo/SO_0000704",
        namespace="SO",
        description="A region that encodes a functional transcript"
    )
    print("  ✓ Added Gene (from Sequence Ontology)")

    bio_kg.add_type(
        "Protein",
        dict,
        uri="http://purl.obolibrary.org/obo/PR_000000001",
        namespace="UniProt",
        description="A protein or protein complex"
    )
    print("  ✓ Added Protein (from UniProt)")

    bio_kg.add_type(
        "Disease",
        dict,
        uri="http://purl.obolibrary.org/obo/DOID_4",
        namespace="DO",
        description="A disease or medical condition"
    )
    print("  ✓ Added Disease (from Disease Ontology)")

    bio_kg.add_type(
        "Drug",
        dict,
        namespace="DrugBank",
        description="A pharmaceutical compound"
    )
    print("  ✓ Added Drug (from DrugBank)")

    bio_kg.add_type(
        "Pathway",
        dict,
        namespace="KEGG",
        description="A biological pathway"
    )
    print("  ✓ Added Pathway (from KEGG)")

    # =========================================================================
    # STEP 2: Add relations (many-to-many!)
    # =========================================================================
    print("\n🔗 Step 2: Adding relational morphisms...")

    # Gene → Protein (one gene can code for many protein isoforms)
    codes_for = bio_kg.add_relation(
        "codes_for",
        "Gene",
        "Protein",
        cardinality=Cardinality.ONE_TO_MANY,
        description="Gene codes for protein product"
    )
    print(f"  ✓ {codes_for}")

    # Protein ↔ Disease (complex many-to-many associations)
    associated_with = bio_kg.add_relation(
        "associated_with",
        "Protein",
        "Disease",
        cardinality=Cardinality.MANY_TO_MANY,
        description="Protein is associated with disease (from literature)"
    )
    print(f"  ✓ {associated_with}")

    # Drug ↔ Disease (drugs can treat multiple diseases)
    treats = bio_kg.add_relation(
        "treats",
        "Drug",
        "Disease",
        cardinality=Cardinality.MANY_TO_MANY,
        description="Drug treats disease"
    )
    print(f"  ✓ {treats}")

    # Protein → Pathway (proteins participate in pathways)
    participates_in = bio_kg.add_relation(
        "participates_in",
        "Protein",
        "Pathway",
        cardinality=Cardinality.MANY_TO_MANY,
        description="Protein participates in biological pathway"
    )
    print(f"  ✓ {participates_in}")

    # Drug → Protein (drugs target proteins)
    targets = bio_kg.add_relation(
        "targets",
        "Drug",
        "Protein",
        cardinality=Cardinality.MANY_TO_MANY,
        description="Drug targets protein"
    )
    print(f"  ✓ {targets}")

    # =========================================================================
    # STEP 3: Complex queries via composition
    # =========================================================================
    print("\n🔍 Step 3: Demonstrating compositional queries...")

    # Query 1: Gene → Disease pathway
    print("\n  Query 1: Gene → Disease")
    gene_to_disease = bio_kg.compose("codes_for", "associated_with")
    print(f"    Composed: {gene_to_disease}")
    print(f"    Meaning: Find diseases associated with genes")
    print(f"    Cardinality: {gene_to_disease.cardinality.value}")

    # Query 2: Gene → Pathway (what pathways does a gene participate in?)
    print("\n  Query 2: Gene → Pathway")
    gene_to_pathway = bio_kg.compose("codes_for", "participates_in")
    print(f"    Composed: {gene_to_pathway}")
    print(f"    Meaning: Find pathways a gene participates in")
    print(f"    Cardinality: {gene_to_pathway.cardinality.value}")

    # Query 3: Drug → Disease → Protein (repositioning query)
    print("\n  Query 3: Drug repositioning via disease")
    # Drug → Disease (treats), then Disease → Protein (reverse of associated_with)
    disease_to_protein = associated_with.dagger()  # Disease → Protein

    drug_repositioning = treats >> disease_to_protein
    print(f"    Composed: {drug_repositioning}")
    print(f"    Meaning: Find proteins related to diseases a drug treats")
    print(f"    Use case: Drug repositioning - find new protein targets")
    print(f"    Cardinality: {drug_repositioning.cardinality.value}")

    # =========================================================================
    # STEP 4: Frobenius structure
    # =========================================================================
    print("\n⚛️  Step 4: Demonstrating Frobenius structure...")

    # Every type automatically gets diagonal and codiagonal
    gene_type = bio_kg.types["Gene"]

    delta = FrobeniusStructure.diagonal(gene_type)
    nabla = FrobeniusStructure.codiagonal(gene_type)

    print(f"  Diagonal (copy): {delta}")
    print(f"  Codiagonal (merge): {nabla}")

    # Verify separability law
    is_separable = FrobeniusStructure.verify_separability(gene_type)
    print(f"  Separability law holds: {is_separable} ✓")

    # =========================================================================
    # STEP 5: Path discovery
    # =========================================================================
    print("\n🛤️  Step 5: Discovering all paths from Gene to Drug...")

    paths = bio_kg.get_all_paths("Gene", "Drug", max_length=4)

    print(f"  Found {len(paths)} path(s):")
    for i, path in enumerate(paths, 1):
        print(f"    Path {i}: {' → '.join(path)}")

    # =========================================================================
    # STEP 6: First-order logic export
    # =========================================================================
    print("\n📐 Step 6: First-order logic representation...")

    fol = bio_kg.to_first_order_logic()
    print("\n" + "-" * 70)
    print(fol)
    print("-" * 70)

    # =========================================================================
    # Summary
    # =========================================================================
    print("\n" + "=" * 70)
    print("✨ Summary")
    print("=" * 70)
    print(f"  Olog: {bio_kg}")
    print(f"  Types: {len(bio_kg.types)}")
    print(f"  Relations: {len(bio_kg.relations)}")
    print(f"  Paths from Gene to Drug: {len(paths)}")
    print("\n🎯 Key insights:")
    print("  • Relational ologs naturally represent many-to-many relationships")
    print("  • Complex queries emerge from simple relation composition")
    print("  • Frobenius structure provides copy/merge operations")
    print("  • Path discovery enables knowledge graph exploration")
    print("  • First-order logic export enables formal reasoning")
    print("=" * 70)

    return bio_kg


def demonstrate_precision_medicine_query(bio_kg):
    """
    Demonstrate a precision medicine query using the knowledge graph.

    Scenario: Given a patient's genetic profile, find potential treatments.

    Args:
        bio_kg: The biomedical knowledge graph
    """
    print("\n" + "=" * 70)
    print("💊 Precision Medicine Query Example")
    print("=" * 70)

    print("\nScenario: Patient has genetic variant in BRCA1 gene")
    print("Question: What drugs might be relevant?")

    # Compose the query: Gene → Protein → Disease → Drug
    codes_for = bio_kg.relations["codes_for"]
    associated_with = bio_kg.relations["associated_with"]
    treats = bio_kg.relations["treats"]

    # Need to reverse treats to go Disease → Drug
    treats_inverse = treats.dagger()

    # Build the full pipeline
    gene_to_drug = codes_for >> associated_with >> treats_inverse

    print(f"\nQuery composition:")
    print(f"  {gene_to_drug}")
    print(f"  {gene_to_drug.dom} → {gene_to_drug.cod}")

    print(f"\nExecution would:")
    print(f"  1. Find proteins coded by BRCA1 gene")
    print(f"  2. Find diseases associated with those proteins")
    print(f"  3. Find drugs that treat those diseases")

    print(f"\nCardinality: {gene_to_drug.cardinality.value}")
    print(f"  (One gene can lead to multiple potential drug candidates)")

    print("\n" + "=" * 70)


if __name__ == "__main__":
    # Create and demonstrate the knowledge graph
    bio_kg = create_biomedical_kg()

    # Demonstrate precision medicine query
    demonstrate_precision_medicine_query(bio_kg)

    print("\n🎉 Biomedical knowledge graph demonstration complete!")
    print("\nNext steps:")
    print("  • Add concrete data sources (Gene Ontology, DrugBank APIs)")
    print("  • Implement execute_impl() for relational morphisms")
    print("  • Add optimizer integration for query optimization")
    print("  • Create visualization of the knowledge graph")
    print("  • Add evidence tracking and confidence scores")
