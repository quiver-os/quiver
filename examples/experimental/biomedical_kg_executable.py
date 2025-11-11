"""
Executable Biomedical Knowledge Graph Example

This demonstrates ACTUAL EXECUTION of relational queries using in-memory backend.
Unlike the original biomedical_kg.py which only showed structure, this example
runs real multi-hop queries over a sample dataset.

This is Phase 1 of the Universal Data Interface vision:
- ✅ In-memory execution working
- ✅ Real data with realistic relationships
- ✅ Multi-hop compositional queries
- ⏳ Backend adapters (PostgreSQL, Neo4j) - coming in Phase 2
- ⏳ Optimization engine - coming in Phase 3
"""

from quiver.experimental.relations.datasets.biomedical import load_biomedical_kg


def main():
    print("=" * 80)
    print("🧬 EXECUTABLE Biomedical Knowledge Graph")
    print("=" * 80)
    print("\nPhase 1: In-Memory Execution with Real Queries\n")

    # Load knowledge graph with executable relations
    bio_kg = load_biomedical_kg()

    print(f"✓ Loaded {bio_kg}")
    print(f"  Types: {list(bio_kg.types.keys())}")
    print(f"  Relations: {list(bio_kg.relations.keys())}")
    print()

    # =========================================================================
    # Query 1: Gene → Disease pathway
    # =========================================================================
    print("=" * 80)
    print("Query 1: Gene → Disease Pathway")
    print("=" * 80)
    print("\nQuestion: What diseases is BRCA1 associated with?\n")

    # Compose query
    gene_to_disease = bio_kg.compose("codes_for", "associated_with")
    print(f"Composition: {gene_to_disease}\n")

    # Execute!
    diseases = gene_to_disease.execute("BRCA1")

    print(f"Results:")
    print(f"  BRCA1 gene is associated with {len(diseases)} diseases:")
    for disease in sorted(diseases):
        print(f"    • {disease}")

    print()

    # =========================================================================
    # Query 2: Drug Repositioning
    # =========================================================================
    print("=" * 80)
    print("Query 2: Drug Repositioning via Shared Disease")
    print("=" * 80)
    print("\nQuestion: What drugs target diseases related to BRCA1?\n")

    # Compose: Gene → Protein → Disease ← Drug (using dagger!)
    treats_inverse = bio_kg.relations["treats"].dagger()  # Drug ← Disease
    drug_repositioning = gene_to_disease >> treats_inverse

    print(f"Composition: codes_for >> associated_with >> treats†\n")
    print(f"Composed relation: {drug_repositioning}\n")

    # Execute!
    candidate_drugs = drug_repositioning.execute("BRCA1")

    print(f"Results:")
    print(f"  Found {len(candidate_drugs)} drug candidates for BRCA1-related diseases:")
    for drug in sorted(candidate_drugs):
        print(f"    • {drug}")

    print()

    # =========================================================================
    # Query 3: Multi-hop Biological Process Query
    # =========================================================================
    print("=" * 80)
    print("Query 3: Gene → Biological Process")
    print("=" * 80)
    print("\nQuestion: What biological processes does TP53 participate in?\n")

    # Compose: Gene → Protein → Biological Process
    gene_to_process = bio_kg.compose("codes_for", "participates_in")

    print(f"Composition: {gene_to_process}\n")

    # Execute!
    processes = gene_to_process.execute("TP53")

    print(f"Results:")
    print(f"  TP53 participates in {len(processes)} biological processes:")
    for process in sorted(processes):
        print(f"    • {process}")

    print()

    # =========================================================================
    # Query 4: Inverse Queries (Dagger Operation)
    # =========================================================================
    print("=" * 80)
    print("Query 4: Reverse Queries using Dagger (†)")
    print("=" * 80)
    print("\nQuestion: Which genes code for proteins that participate in DNA repair?\n")

    # Inverse composition: Gene ← Protein ← BiologicalProcess
    codes_for_inv = bio_kg.relations["codes_for"].dagger()
    participates_inv = bio_kg.relations["participates_in"].dagger()

    # Compose: BiologicalProcess → Protein → Gene
    process_to_gene = participates_inv >> codes_for_inv

    print(f"Composition: participates_in† >> codes_for†\n")
    print(f"Composed relation: {process_to_gene}\n")

    # Execute!
    dna_repair_genes = process_to_gene.execute("DNA_repair")

    print(f"Results:")
    print(f"  Found {len(dna_repair_genes)} genes involved in DNA repair:")
    for gene in sorted(dna_repair_genes):
        print(f"    • {gene}")

    print()

    # =========================================================================
    # Query 5: Complex Multi-Backend Query (Simulated)
    # =========================================================================
    print("=" * 80)
    print("Query 5: Precision Medicine Query")
    print("=" * 80)
    print("\nQuestion: Find drugs that target proteins coded by EGFR\n")
    print("This simulates what will be federated across multiple backends in Phase 5\n")

    # Compose: Gene → Protein ← Drug (targets is Drug → Protein, so use dagger)
    targets_inv = bio_kg.relations["targets"].dagger()  # Protein → Drug
    gene_to_drugs = bio_kg.relations["codes_for"] >> targets_inv

    print(f"Composition: codes_for >> targets†\n")

    # Execute!
    egfr_drugs = gene_to_drugs.execute("EGFR")

    print(f"Results:")
    print(f"  Found {len(egfr_drugs)} drugs targeting EGFR:")
    for drug in sorted(egfr_drugs):
        print(f"    • {drug}")

    print()

    # =========================================================================
    # Statistics & Next Steps
    # =========================================================================
    print("=" * 80)
    print("📊 Execution Statistics")
    print("=" * 80)
    print()

    total_edges = sum(rel.size() for rel in bio_kg.relations.values())
    print(f"Knowledge Graph Size:")
    print(f"  • Types: {len(bio_kg.types)}")
    print(f"  • Relations: {len(bio_kg.relations)}")
    print(f"  • Total edges: {total_edges}")
    print()

    print("Relation Cardinalities:")
    for name, rel in bio_kg.relations.items():
        print(f"  • {name}: {rel.cardinality.value} ({rel.size()} edges)")

    print()
    print("=" * 80)
    print("✅ Phase 1 Complete: In-Memory Execution Working!")
    print("=" * 80)
    print()
    print("What we've demonstrated:")
    print("  ✓ Compositional queries with >>")
    print("  ✓ Dagger operations for inverse queries")
    print("  ✓ Multi-hop graph traversal")
    print("  ✓ Cardinality-aware execution")
    print("  ✓ Type-safe composition")
    print()
    print("Next Steps (Phase 2):")
    print("  • PostgreSQL backend adapter")
    print("  • Pattern recognition (R;R° → window functions)")
    print("  • Query optimization using categorical laws")
    print("  • Benchmark against hand-written SQL")
    print()
    print("Vision: Universal Data Interface")
    print("  • Same queries across PostgreSQL, Neo4j, SPARQL, GraphQL, REST")
    print("  • Provably correct optimization via category theory")
    print("  • Natural language → categorical query → optimized execution")
    print()
    print("🚀 The Semantic Web Resurrector would be proud!")
    print()


if __name__ == "__main__":
    main()
