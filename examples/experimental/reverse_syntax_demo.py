"""
Reverse Syntax Demo

Shows all three ways to reverse a relation in Quiver:
1. .reverse() - Recommended for readability
2. ~ operator - Concise for power users
3. .dagger() - For mathematical precision

All three are equivalent and produce the same result.
"""

from quiver.experimental.relations.datasets.biomedical import load_biomedical_kg


def demonstrate_reverse_syntax():
    print("=" * 80)
    print("🔄 Reverse Operation: Three Syntaxes")
    print("=" * 80)
    print()

    # Load knowledge graph
    bio_kg = load_biomedical_kg()
    treats = bio_kg.relations["treats"]

    # =========================================================================
    # Method 1: .reverse() - RECOMMENDED
    # =========================================================================
    print("Method 1: .reverse() - Recommended for readability")
    print("-" * 80)
    print()

    treated_by_1 = treats.reverse()

    print(f"Code:   treated_by = treats.reverse()")
    print(f"Type:   {treated_by_1.dom.name} → {treated_by_1.cod.name}")
    print(f"Name:   {treated_by_1.name}")
    print()
    print("Why use this:")
    print("  ✅ Most intuitive for non-mathematicians")
    print("  ✅ Clear what it does ('reverse the relation')")
    print("  ✅ Familiar to Python developers")
    print("  ✅ Self-documenting code")
    print()

    result = treated_by_1.execute("breast_cancer")
    print(f"Example execution:")
    print(f"  treated_by.execute('breast_cancer') = {sorted(result)}")
    print()

    # =========================================================================
    # Method 2: ~ operator - CONCISE
    # =========================================================================
    print("Method 2: ~ operator - Concise for power users")
    print("-" * 80)
    print()

    treated_by_2 = ~treats

    print(f"Code:   treated_by = ~treats")
    print(f"Type:   {treated_by_2.dom.name} → {treated_by_2.cod.name}")
    print(f"Name:   {treated_by_2.name}")
    print()
    print("Why use this:")
    print("  ✅ Very concise")
    print("  ✅ Great for complex compositions")
    print("  ✅ Visual symmetry with mathematical notation")
    print("  ✅ Familiar from bitwise operations")
    print()

    result = treated_by_2.execute("breast_cancer")
    print(f"Example execution:")
    print(f"  (~treats).execute('breast_cancer') = {sorted(result)}")
    print()

    # =========================================================================
    # Method 3: .dagger() - MATHEMATICAL
    # =========================================================================
    print("Method 3: .dagger() - For mathematical precision")
    print("-" * 80)
    print()

    treated_by_3 = treats.dagger()

    print(f"Code:   treated_by = treats.dagger()")
    print(f"Type:   {treated_by_3.dom.name} → {treated_by_3.cod.name}")
    print(f"Name:   {treated_by_3.name}")
    print()
    print("Why use this:")
    print("  ✅ Precise category theory terminology")
    print("  ✅ Matches mathematical literature")
    print("  ✅ Used in academic papers (dagger = †)")
    print("  ✅ Compatible with existing code")
    print()

    result = treated_by_3.execute("breast_cancer")
    print(f"Example execution:")
    print(f"  treats.dagger().execute('breast_cancer') = {sorted(result)}")
    print()

    # =========================================================================
    # All Three Are Equivalent!
    # =========================================================================
    print("=" * 80)
    print("✅ All Three Methods Produce Identical Results")
    print("=" * 80)
    print()

    print("Verification:")
    print(f"  treats.reverse().dom  == ~treats.dom     == treats.dagger().dom")
    print(f"  {treated_by_1.dom.name:20} == {treated_by_2.dom.name:20} == {treated_by_3.dom.name}")
    print()
    print(f"  treats.reverse().cod  == ~treats.cod     == treats.dagger().cod")
    print(f"  {treated_by_1.cod.name:20} == {treated_by_2.cod.name:20} == {treated_by_3.cod.name}")
    print()

    # =========================================================================
    # Use in Complex Compositions
    # =========================================================================
    print("=" * 80)
    print("🎯 Using Reverse in Complex Queries")
    print("=" * 80)
    print()

    codes_for = bio_kg.relations["codes_for"]
    associated_with = bio_kg.relations["associated_with"]

    # Style 1: Verbose and readable
    print("Style 1: Verbose (good for beginners)")
    print("-" * 80)
    query1 = codes_for >> associated_with >> treats.reverse()
    print(f"query = codes_for >> associated_with >> treats.reverse()")
    print(f"  Gene → Protein → Disease → Drug")
    print()

    # Style 2: Concise with ~ (good for experts)
    print("Style 2: Concise (good for power users)")
    print("-" * 80)
    query2 = codes_for >> associated_with >> ~treats
    print(f"query = codes_for >> associated_with >> ~treats")
    print(f"  Gene → Protein → Disease → Drug")
    print()

    # Style 3: Multiple reverses
    print("Style 3: Multiple reverses")
    print("-" * 80)
    query3 = ~associated_with >> ~codes_for
    print(f"query = ~associated_with >> ~codes_for")
    print(f"  Disease → Protein (reversed), Protein → Gene (reversed)")
    print(f"  Composed: Disease → Protein → Gene")
    print()

    # Execute all three
    result1 = query1.execute("BRCA1")
    result2 = query2.execute("BRCA1")

    print("Results (query1 and query2 are equivalent):")
    print(f"  BRCA1 → drugs: {sorted(result1)}")
    print()

    # =========================================================================
    # Recommendations
    # =========================================================================
    print("=" * 80)
    print("💡 Recommendations")
    print("=" * 80)
    print()

    print("Use .reverse() when:")
    print("  • Writing code for others to read")
    print("  • Teaching or documentation")
    print("  • Want maximum clarity")
    print()

    print("Use ~ when:")
    print("  • Writing complex compositions")
    print("  • Want concise syntax")
    print("  • Comfortable with operators")
    print()

    print("Use .dagger() when:")
    print("  • Writing academic papers")
    print("  • Following category theory literature")
    print("  • Want precise mathematical terminology")
    print()

    print("=" * 80)
    print("✨ Choose the style that fits your context!")
    print("=" * 80)
    print()


if __name__ == "__main__":
    demonstrate_reverse_syntax()
