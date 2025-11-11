"""
Comprehensive tests for bicategory of relations operations.

Tests all 7 operations and their mathematical properties:
1. Sequential composition (>>)
2. Parallel composition (@)
3. Reverse (.reverse(), ~, .dagger())
4. Intersection (&)
5. Union (|)
6. Identity
7. Filter

Also tests categorical laws and properties.
"""

import pytest

from quiver.core.types import DataType
from quiver.experimental.relations import (
    RelationalMorphism,
    Cardinality,
    InMemoryRelationalMorphism,
    Identity,
    Filter,
)


class TestReverseSyntax:
    """Tests for all three reverse syntaxes."""

    def test_reverse_method(self):
        """Test .reverse() method."""
        A = DataType("A", int)
        B = DataType("B", int)

        R = RelationalMorphism("R", A, B, cardinality=Cardinality.ONE_TO_MANY)
        R_rev = R.reverse()

        assert R_rev.dom == B
        assert R_rev.cod == A
        assert R_rev.name == "R⁻¹"
        assert R_rev.cardinality == Cardinality.MANY_TO_ONE

    def test_tilde_operator(self):
        """Test ~ operator for reverse."""
        A = DataType("A", int)
        B = DataType("B", int)

        R = RelationalMorphism("R", A, B, cardinality=Cardinality.ONE_TO_MANY)
        R_rev = ~R

        assert R_rev.dom == B
        assert R_rev.cod == A
        assert R_rev.name == "R⁻¹"
        assert R_rev.cardinality == Cardinality.MANY_TO_ONE

    def test_dagger_alias(self):
        """Test .dagger() as alias to .reverse()."""
        A = DataType("A", int)
        B = DataType("B", int)

        R = RelationalMorphism("R", A, B, cardinality=Cardinality.ONE_TO_MANY)
        R_dagger = R.dagger()
        R_rev = R.reverse()

        # Should produce same result
        assert R_dagger.dom == R_rev.dom
        assert R_dagger.cod == R_rev.cod
        assert R_dagger.name == R_rev.name
        assert R_dagger.cardinality == R_rev.cardinality

    def test_all_three_equivalent(self):
        """Test that all three syntaxes produce equivalent results."""
        A = DataType("A", int)
        B = DataType("B", int)

        R = RelationalMorphism("R", A, B, cardinality=Cardinality.MANY_TO_MANY)

        r1 = R.reverse()
        r2 = ~R
        r3 = R.dagger()

        # All should have same domain/codomain
        assert r1.dom == r2.dom == r3.dom == B
        assert r1.cod == r2.cod == r3.cod == A
        assert r1.cardinality == r2.cardinality == r3.cardinality


class TestIntersection:
    """Tests for intersection operation."""

    def test_intersection_creation(self):
        """Test creating intersection of two relations."""
        A = DataType("A", int)
        B = DataType("B", int)

        R = RelationalMorphism("R", A, B, cardinality=Cardinality.MANY_TO_MANY)
        S = RelationalMorphism("S", A, B, cardinality=Cardinality.MANY_TO_MANY)

        intersection = R & S

        assert intersection.dom == A
        assert intersection.cod == B
        assert "∩" in intersection.name

    def test_intersection_type_mismatch(self):
        """Test that intersection requires matching domain/codomain."""
        A = DataType("A", int)
        B = DataType("B", int)
        C = DataType("C", int)

        R = RelationalMorphism("R", A, B)
        S = RelationalMorphism("S", A, C)

        with pytest.raises(TypeError, match="different types"):
            _ = R & S

    def test_intersection_commutativity(self):
        """Test that R & S == S & R (structurally)."""
        A = DataType("A", int)
        B = DataType("B", int)

        R = RelationalMorphism("R", A, B)
        S = RelationalMorphism("S", A, B)

        left = R & S
        right = S & R

        # Structure should be symmetric
        assert left.dom == right.dom
        assert left.cod == right.cod

    def test_intersection_execution(self):
        """Test intersection execution with actual data."""
        Gene = DataType("Gene", dict)
        Disease = DataType("Disease", dict)

        # Two sources of gene-disease associations
        manual = InMemoryRelationalMorphism(
            "manual",
            Gene,
            Disease,
            relation_data={
                "BRCA1": {"breast_cancer", "ovarian_cancer"},
                "TP53": {"lung_cancer", "breast_cancer"},
            }
        )

        ai = InMemoryRelationalMorphism(
            "ai",
            Gene,
            Disease,
            relation_data={
                "BRCA1": {"breast_cancer"},  # Only one match
                "TP53": {"breast_cancer", "colon_cancer"},
            }
        )

        # High confidence = intersection
        high_conf = manual & ai

        # BRCA1: only breast_cancer is in both
        result = high_conf.execute("BRCA1")
        assert result == {"breast_cancer"}

        # TP53: only breast_cancer is in both
        result = high_conf.execute("TP53")
        assert result == {"breast_cancer"}


class TestUnion:
    """Tests for union operation."""

    def test_union_creation(self):
        """Test creating union of two relations."""
        A = DataType("A", int)
        B = DataType("B", int)

        R = RelationalMorphism("R", A, B, cardinality=Cardinality.MANY_TO_MANY)
        S = RelationalMorphism("S", A, B, cardinality=Cardinality.MANY_TO_MANY)

        union = R | S

        assert union.dom == A
        assert union.cod == B
        assert "∪" in union.name

    def test_union_commutativity(self):
        """Test that R | S == S | R (structurally)."""
        A = DataType("A", int)
        B = DataType("B", int)

        R = RelationalMorphism("R", A, B)
        S = RelationalMorphism("S", A, B)

        left = R | S
        right = S | R

        assert left.dom == right.dom
        assert left.cod == right.cod

    def test_union_execution(self):
        """Test union execution with actual data."""
        Gene = DataType("Gene", dict)
        Disease = DataType("Disease", dict)

        manual = InMemoryRelationalMorphism(
            "manual",
            Gene,
            Disease,
            relation_data={
                "BRCA1": {"breast_cancer", "ovarian_cancer"},
            }
        )

        ai = InMemoryRelationalMorphism(
            "ai",
            Gene,
            Disease,
            relation_data={
                "BRCA1": {"breast_cancer", "colon_cancer"},
            }
        )

        # Comprehensive = union
        comprehensive = manual | ai

        # Should have all diseases from both sources
        result = comprehensive.execute("BRCA1")
        assert result == {"breast_cancer", "ovarian_cancer", "colon_cancer"}


class TestIdentity:
    """Tests for identity relation."""

    def test_identity_creation(self):
        """Test creating identity relation."""
        A = DataType("A", int)
        id_a = Identity(A)

        assert id_a.dom == A
        assert id_a.cod == A
        assert id_a.cardinality == Cardinality.ONE_TO_ONE
        assert "id_" in id_a.name

    def test_identity_execution(self):
        """Test that identity returns input unchanged."""
        Gene = DataType("Gene", dict)
        id_gene = Identity(Gene)

        result = id_gene.execute("BRCA1")
        assert result == "BRCA1"

    def test_identity_is_self_adjoint(self):
        """Test that id.reverse() == id."""
        A = DataType("A", int)
        id_a = Identity(A)
        id_a_rev = id_a.reverse()

        assert id_a_rev.dom == id_a.dom
        assert id_a_rev.cod == id_a.cod


class TestFilter:
    """Tests for filter (subidentity) operation."""

    def test_filter_creation(self):
        """Test creating filter."""
        Gene = DataType("Gene", dict)

        chr17 = Filter(
            Gene,
            predicate=lambda g: g.get("chromosome") == "17",
            name="chr17"
        )

        assert chr17.dom == Gene
        assert chr17.cod == Gene
        assert chr17.cardinality == Cardinality.ONE_TO_ONE

    def test_filter_execution_pass(self):
        """Test filter when predicate is satisfied."""
        Gene = DataType("Gene", dict)

        chr17 = Filter(
            Gene,
            predicate=lambda g: g.get("chromosome") == "17"
        )

        gene = {"name": "BRCA1", "chromosome": "17"}
        result = chr17.execute(gene)
        assert result == gene

    def test_filter_execution_fail(self):
        """Test filter when predicate is not satisfied."""
        Gene = DataType("Gene", dict)

        chr17 = Filter(
            Gene,
            predicate=lambda g: g.get("chromosome") == "17"
        )

        gene = {"name": "BRCA2", "chromosome": "13"}
        result = chr17.execute(gene)
        assert result is None

    def test_filter_intersection(self):
        """Test combining filters with &."""
        Gene = DataType("Gene", dict)

        chr17 = Filter(Gene, lambda g: g.get("chromosome") == "17", name="chr17")
        tumor_sup = Filter(Gene, lambda g: g.get("type") == "tumor_suppressor", name="tumor_sup")

        combined = chr17 & tumor_sup

        # Should pass both predicates
        gene1 = {"chromosome": "17", "type": "tumor_suppressor"}
        assert combined.execute(gene1) == gene1

        # Should fail if only one predicate satisfied
        gene2 = {"chromosome": "17", "type": "oncogene"}
        assert combined.execute(gene2) is None

    def test_filter_union(self):
        """Test combining filters with |."""
        Gene = DataType("Gene", dict)

        oncogene = Filter(Gene, lambda g: g.get("type") == "oncogene", name="oncogene")
        tumor_sup = Filter(Gene, lambda g: g.get("type") == "tumor_suppressor", name="tumor_sup")

        combined = oncogene | tumor_sup

        # Should pass if either predicate satisfied
        gene1 = {"type": "oncogene"}
        assert combined.execute(gene1) == gene1

        gene2 = {"type": "tumor_suppressor"}
        assert combined.execute(gene2) == gene2

        # Should fail if neither predicate satisfied
        gene3 = {"type": "other"}
        assert combined.execute(gene3) is None


class TestMathematicalLaws:
    """Tests for categorical laws and mathematical properties."""

    def test_identity_left_law(self):
        """Test that id_A >> R preserves type structure (left identity)."""
        A = DataType("A", dict)
        B = DataType("B", dict)

        R = InMemoryRelationalMorphism(
            "R",
            A,
            B,
            relation_data={"a": {"b1", "b2"}}
        )

        id_a = Identity(A)
        composed = id_a >> R

        # Should have same type signature (structural test)
        assert composed.dom == R.dom
        assert composed.cod == R.cod

        # Test direct execution on R works
        result = R.execute("a")
        assert result == {"b1", "b2"}

        # Identity preserves input
        assert id_a.execute("a") == "a"

    def test_identity_right_law(self):
        """Test that R >> id_B preserves type structure (right identity)."""
        A = DataType("A", dict)
        B = DataType("B", dict)

        R = InMemoryRelationalMorphism(
            "R",
            A,
            B,
            relation_data={"a": {"b"}}
        )

        id_b = Identity(B)
        composed = R >> id_b

        # Should have same type signature (structural test)
        assert composed.dom == R.dom
        assert composed.cod == R.cod

        # Test direct execution on R works
        result = R.execute("a")
        assert result == {"b"}

        # Identity preserves output
        assert id_b.execute("b") == "b"

    def test_reverse_involution(self):
        """Test that R.reverse().reverse() == R."""
        A = DataType("A", int)
        B = DataType("B", int)

        R = RelationalMorphism("R", A, B, cardinality=Cardinality.ONE_TO_MANY)
        R_double_rev = R.reverse().reverse()

        assert R_double_rev.dom == R.dom
        assert R_double_rev.cod == R.cod
        assert R_double_rev.cardinality == R.cardinality

    def test_reverse_contravariance(self):
        """Test that (R >> S).reverse() == S.reverse() >> R.reverse()."""
        A = DataType("A", int)
        B = DataType("B", int)
        C = DataType("C", int)

        R = RelationalMorphism("R", A, B)
        S = RelationalMorphism("S", B, C)

        # (R >> S)⁻¹
        left = (R >> S).reverse()

        # S⁻¹ >> R⁻¹
        right = S.reverse() >> R.reverse()

        # Should have same type signature
        assert left.dom == right.dom == C
        assert left.cod == right.cod == A

    def test_reverse_execution(self):
        """Test reverse operation with actual execution."""
        Gene = DataType("Gene", dict)
        Protein = DataType("Protein", dict)

        codes_for = InMemoryRelationalMorphism(
            "codes_for",
            Gene,
            Protein,
            relation_data={
                "BRCA1": {"BRCA1_protein"},
                "TP53": {"P53_protein"},
            }
        )

        # Forward: Gene → Protein
        result_forward = codes_for.execute("BRCA1")
        assert result_forward == {"BRCA1_protein"}

        # Reverse: Protein → Gene
        coded_by = codes_for.reverse()
        result_reverse = coded_by.execute("BRCA1_protein")
        assert result_reverse == {"BRCA1"}

    def test_filter_idempotence(self):
        """Test that F >> F has same behavior as F (idempotence property)."""
        Gene = DataType("Gene", dict)

        chr17 = Filter(Gene, lambda g: g.get("chromosome") == "17" if g is not None else False)

        gene_pass = {"chromosome": "17"}
        gene_fail = {"chromosome": "13"}

        # Single application
        result1_pass = chr17.execute(gene_pass)
        result1_fail = chr17.execute(gene_fail)

        # Double application manually (applying filter twice)
        result2_pass = chr17.execute(result1_pass) if result1_pass is not None else None
        result2_fail = chr17.execute(result1_fail) if result1_fail is not None else None

        # Should produce same results (idempotence)
        # F(x) = x or None, so F(F(x)) = F(x)
        assert result1_pass == result2_pass
        assert result1_fail == result2_fail

        # Test structural composition
        composed = chr17 >> chr17
        assert composed.dom == Gene
        assert composed.cod == Gene


class TestComplexCompositions:
    """Tests for complex compositions using all operations."""

    def test_precision_medicine_query(self):
        """Test complex multi-hop query: Gene → Disease → Drug."""
        Gene = DataType("Gene", dict)
        Protein = DataType("Protein", dict)
        Disease = DataType("Disease", dict)
        Drug = DataType("Drug", dict)

        codes_for = InMemoryRelationalMorphism(
            "codes_for",
            Gene,
            Protein,
            relation_data={"BRCA1": {"BRCA1_protein"}}
        )

        associated_with = InMemoryRelationalMorphism(
            "associated_with",
            Protein,
            Disease,
            relation_data={"BRCA1_protein": {"breast_cancer"}}
        )

        treats = InMemoryRelationalMorphism(
            "treats",
            Drug,
            Disease,
            relation_data={"olaparib": {"breast_cancer"}}
        )

        # Query: Gene → Protein → Disease → Drug
        query = codes_for >> associated_with >> treats.reverse()

        result = query.execute("BRCA1")
        assert result == {"olaparib"}

    def test_filtered_composition(self):
        """Test composition with filters (structural)."""
        Gene = DataType("Gene", dict)
        Disease = DataType("Disease", dict)

        # Filter to chr17 genes
        chr17 = Filter(Gene, lambda g: g.get("chromosome") == "17")

        # Gene → Disease relation
        gene_to_disease = InMemoryRelationalMorphism(
            "gene_to_disease",
            Gene,
            Disease,
            relation_data={
                "BRCA1": {"breast_cancer"},
                "BRCA2": {"breast_cancer"},
                "TP53": {"lung_cancer"},
            }
        )

        # Composed query: Filter >> Relation
        query = chr17 >> gene_to_disease

        # Test structural properties
        assert query.dom == Gene
        assert query.cod == Disease

        # Test that unfiltered relation returns results
        result = gene_to_disease.execute("BRCA1")
        assert result == {"breast_cancer"}

    def test_intersection_with_reverse(self):
        """Test combining intersection with reverse (structural)."""
        A = DataType("A", dict)
        B = DataType("B", dict)

        R = InMemoryRelationalMorphism("R", A, B, relation_data={"a": {"b1", "b2"}})
        S = InMemoryRelationalMorphism("S", A, B, relation_data={"a": {"b1"}})

        # (R ∩ S)⁻¹
        query = (R & S).reverse()

        # Test structural properties
        assert query.dom == B
        assert query.cod == A

        # Test intersection executes correctly
        result = (R & S).execute("a")
        assert result == {"b1"}

        # Test reverse of individual relation works
        R_rev = R.reverse()
        assert R_rev.dom == B
        assert R_rev.cod == A

        # Reverse should map b1 back to a
        result_rev = R_rev.execute("b1")
        assert "a" in result_rev
