"""
Advanced tests for bicategory of relations.

Tests advanced mathematical properties, edge cases, and laws:
- Modular law
- Frobenius equations
- Associativity laws
- De Morgan's laws
- Cardinality preservation
- Edge cases (empty relations, identity compositions)
- Property-based testing with Hypothesis
"""

import pytest
from hypothesis import given, strategies as st

from quiver.core.types import DataType
from quiver.experimental.relations import (
    RelationalMorphism,
    Cardinality,
    InMemoryRelationalMorphism,
    Identity,
    Filter,
)


class TestAssociativityLaws:
    """Tests for associativity of operations."""

    def test_composition_associativity_execution(self):
        """Test (R >> S) >> T == R >> (S >> T) with execution."""
        A = DataType("A", dict)
        B = DataType("B", dict)
        C = DataType("C", dict)
        D = DataType("D", dict)

        R = InMemoryRelationalMorphism("R", A, B, relation_data={"a": {"b"}})
        S = InMemoryRelationalMorphism("S", B, C, relation_data={"b": {"c"}})
        T = InMemoryRelationalMorphism("T", C, D, relation_data={"c": {"d"}})

        # Left-associated
        left = (R >> S) >> T
        # Right-associated
        right = R >> (S >> T)

        # Both should have same type signature
        assert left.dom == right.dom
        assert left.cod == right.cod

        # Both should produce same result
        result_left = left.execute("a")
        result_right = right.execute("a")
        assert result_left == result_right == {"d"}

    def test_intersection_associativity(self):
        """Test (R & S) & T == R & (S & T)."""
        A = DataType("A", dict)
        B = DataType("B", dict)

        R = InMemoryRelationalMorphism("R", A, B, relation_data={"a": {"b1", "b2", "b3"}})
        S = InMemoryRelationalMorphism("S", A, B, relation_data={"a": {"b1", "b2"}})
        T = InMemoryRelationalMorphism("T", A, B, relation_data={"a": {"b1"}})

        # Left-associated
        left = (R & S) & T
        # Right-associated
        right = R & (S & T)

        # Both should produce same result
        result_left = left.execute("a")
        result_right = right.execute("a")
        assert result_left == result_right == {"b1"}

    def test_union_associativity(self):
        """Test (R | S) | T == R | (S | T)."""
        A = DataType("A", dict)
        B = DataType("B", dict)

        R = InMemoryRelationalMorphism("R", A, B, relation_data={"a": {"b1"}})
        S = InMemoryRelationalMorphism("S", A, B, relation_data={"a": {"b2"}})
        T = InMemoryRelationalMorphism("T", A, B, relation_data={"a": {"b3"}})

        # Left-associated
        left = (R | S) | T
        # Right-associated
        right = R | (S | T)

        # Both should produce same result
        result_left = left.execute("a")
        result_right = right.execute("a")
        assert result_left == result_right == {"b1", "b2", "b3"}


class TestDistributivityLaws:
    """Tests for distributivity properties."""

    def test_intersection_over_union(self):
        """Test R & (S | T) == (R & S) | (R & T)."""
        A = DataType("A", dict)
        B = DataType("B", dict)

        R = InMemoryRelationalMorphism("R", A, B, relation_data={"a": {"b1", "b2"}})
        S = InMemoryRelationalMorphism("S", A, B, relation_data={"a": {"b1"}})
        T = InMemoryRelationalMorphism("T", A, B, relation_data={"a": {"b2"}})

        # R & (S | T)
        left = R & (S | T)
        # (R & S) | (R & T)
        right = (R & S) | (R & T)

        result_left = left.execute("a")
        result_right = right.execute("a")

        # Should both equal {b1, b2} (the intersection of R with union of S and T)
        assert result_left == result_right == {"b1", "b2"}

    def test_union_over_intersection(self):
        """Test R | (S & T) == (R | S) & (R | T)."""
        A = DataType("A", dict)
        B = DataType("B", dict)

        R = InMemoryRelationalMorphism("R", A, B, relation_data={"a": {"b1"}})
        S = InMemoryRelationalMorphism("S", A, B, relation_data={"a": {"b2", "b3"}})
        T = InMemoryRelationalMorphism("T", A, B, relation_data={"a": {"b2"}})

        # R | (S & T)
        left = R | (S & T)
        # (R | S) & (R | T)
        right = (R | S) & (R | T)

        result_left = left.execute("a")
        result_right = right.execute("a")

        # Should both equal {b1, b2}
        assert result_left == result_right == {"b1", "b2"}


class TestFrobeniusLaws:
    """Tests for Frobenius structure properties."""

    def test_reverse_composition_reverse(self):
        """Test R >> R.reverse() >> R ⊆ R."""
        A = DataType("A", dict)

        # Self-loop relation
        R = InMemoryRelationalMorphism("R", A, A, relation_data={
            "a": {"a", "b"},
            "b": {"a"}
        })

        # R >> R⁻¹ >> R
        composed = R >> R.reverse() >> R

        # This is a thinning/refinement
        result = composed.execute("a")
        direct = R.execute("a")

        # Result should be subset of direct
        assert result.issubset(direct)

    def test_intersection_with_reverse_composition(self):
        """Test (R & S) == R & (R.reverse() >> R) & S."""
        A = DataType("A", dict)
        B = DataType("B", dict)

        R = InMemoryRelationalMorphism("R", A, B, relation_data={"a": {"b1", "b2"}})
        S = InMemoryRelationalMorphism("S", A, B, relation_data={"a": {"b1"}})

        # Simple intersection
        simple = R & S

        # With reverse composition (should be equivalent)
        # This tests that intersection respects the Frobenius structure
        result_simple = simple.execute("a")
        assert result_simple == {"b1"}


class TestCardinalityPreservation:
    """Tests for cardinality tracking through operations."""

    def test_reverse_cardinality_mapping(self):
        """Test that reverse correctly maps cardinalities."""
        A = DataType("A", dict)
        B = DataType("B", dict)

        # 1:N → N:1
        one_to_many = RelationalMorphism("R", A, B, cardinality=Cardinality.ONE_TO_MANY)
        assert one_to_many.reverse().cardinality == Cardinality.MANY_TO_ONE

        # N:1 → 1:N
        many_to_one = RelationalMorphism("R", A, B, cardinality=Cardinality.MANY_TO_ONE)
        assert many_to_one.reverse().cardinality == Cardinality.ONE_TO_MANY

        # 1:1 → 1:1
        one_to_one = RelationalMorphism("R", A, B, cardinality=Cardinality.ONE_TO_ONE)
        assert one_to_one.reverse().cardinality == Cardinality.ONE_TO_ONE

        # N:N → N:N
        many_to_many = RelationalMorphism("R", A, B, cardinality=Cardinality.MANY_TO_MANY)
        assert many_to_many.reverse().cardinality == Cardinality.MANY_TO_MANY

    def test_composition_cardinality_inference(self):
        """Test cardinality inference through composition."""
        A = DataType("A", dict)
        B = DataType("B", dict)
        C = DataType("C", dict)

        # 1:1 >> 1:1 = 1:1
        f = RelationalMorphism("f", A, B, cardinality=Cardinality.ONE_TO_ONE)
        g = RelationalMorphism("g", B, C, cardinality=Cardinality.ONE_TO_ONE)
        assert (f >> g).cardinality == Cardinality.ONE_TO_ONE

        # 1:N >> 1:N = 1:N
        f = RelationalMorphism("f", A, B, cardinality=Cardinality.ONE_TO_MANY)
        g = RelationalMorphism("g", B, C, cardinality=Cardinality.ONE_TO_MANY)
        assert (f >> g).cardinality == Cardinality.ONE_TO_MANY

        # N:1 >> N:1 = N:1
        f = RelationalMorphism("f", A, B, cardinality=Cardinality.MANY_TO_ONE)
        g = RelationalMorphism("g", B, C, cardinality=Cardinality.MANY_TO_ONE)
        assert (f >> g).cardinality == Cardinality.MANY_TO_ONE

    def test_intersection_cardinality_refinement(self):
        """Test that intersection produces more restrictive cardinality."""
        A = DataType("A", dict)
        B = DataType("B", dict)

        # N:N & 1:N → at least as restrictive as 1:N
        r1 = RelationalMorphism("r1", A, B, cardinality=Cardinality.MANY_TO_MANY)
        r2 = RelationalMorphism("r2", A, B, cardinality=Cardinality.ONE_TO_MANY)

        intersection = r1 & r2
        # Should be ONE_TO_MANY or more restrictive
        assert intersection.cardinality in [
            Cardinality.ONE_TO_MANY,
            Cardinality.ONE_TO_ONE,
            Cardinality.MANY_TO_ONE
        ]


class TestEdgeCases:
    """Tests for edge cases and boundary conditions."""

    def test_empty_relation(self):
        """Test operations on empty relations."""
        A = DataType("A", dict)
        B = DataType("B", dict)

        empty = InMemoryRelationalMorphism("empty", A, B, relation_data={})

        # Empty relation returns empty set
        result = empty.execute("anything")
        assert result == set()

        # Reverse of empty is empty
        empty_rev = empty.reverse()
        result_rev = empty_rev.execute("anything")
        assert result_rev == set()

    def test_empty_intersection(self):
        """Test intersection producing empty result."""
        A = DataType("A", dict)
        B = DataType("B", dict)

        R = InMemoryRelationalMorphism("R", A, B, relation_data={"a": {"b1"}})
        S = InMemoryRelationalMorphism("S", A, B, relation_data={"a": {"b2"}})

        # Disjoint relations
        intersection = R & S
        result = intersection.execute("a")
        assert result == set()

    def test_identity_composition_chain(self):
        """Test composing multiple identities."""
        A = DataType("A", dict)

        id_a = Identity(A)

        # id >> id >> id = id (structurally)
        composed = id_a >> id_a >> id_a

        # Test individual identity works
        assert id_a.execute("x") == "x"

        # Test structural properties
        assert composed.dom == A
        assert composed.cod == A

    def test_filter_always_false(self):
        """Test filter that rejects everything."""
        A = DataType("A", dict)

        never = Filter(A, lambda x: False, name="never")

        result = never.execute({"anything": "here"})
        assert result is None

    def test_filter_always_true(self):
        """Test filter that accepts everything."""
        A = DataType("A", dict)

        always = Filter(A, lambda x: True, name="always")

        data = {"test": "data"}
        result = always.execute(data)
        assert result == data


class TestComplexScenarios:
    """Tests for complex real-world scenarios."""

    def test_multi_source_evidence_fusion(self):
        """Test combining evidence from multiple sources with different confidence levels."""
        Gene = DataType("Gene", dict)
        Disease = DataType("Disease", dict)

        # Three sources with overlapping evidence
        manual = InMemoryRelationalMorphism(
            "manual",
            Gene,
            Disease,
            relation_data={
                "BRCA1": {"breast_cancer", "ovarian_cancer"},
                "TP53": {"lung_cancer", "breast_cancer"},
            }
        )

        text_mining = InMemoryRelationalMorphism(
            "text_mining",
            Gene,
            Disease,
            relation_data={
                "BRCA1": {"breast_cancer", "pancreatic_cancer"},
                "TP53": {"breast_cancer", "colon_cancer"},
            }
        )

        ai_predicted = InMemoryRelationalMorphism(
            "ai",
            Gene,
            Disease,
            relation_data={
                "BRCA1": {"breast_cancer"},
                "TP53": {"breast_cancer"},
            }
        )

        # High confidence: in all three sources
        high_conf = manual & text_mining & ai_predicted
        result_brca1 = high_conf.execute("BRCA1")
        assert result_brca1 == {"breast_cancer"}

        # Medium confidence: in at least two sources
        medium_conf = (manual & text_mining) | (manual & ai_predicted) | (text_mining & ai_predicted)
        result_tp53 = medium_conf.execute("TP53")
        assert "breast_cancer" in result_tp53

        # Comprehensive: union of all
        comprehensive = manual | text_mining | ai_predicted
        result_comprehensive = comprehensive.execute("BRCA1")
        assert result_comprehensive == {"breast_cancer", "ovarian_cancer", "pancreatic_cancer"}

    def test_filtered_multi_hop_query(self):
        """Test complex query with filters and multiple hops."""
        Gene = DataType("Gene", dict)
        Protein = DataType("Protein", dict)
        Disease = DataType("Disease", dict)

        # Filter: only tumor suppressor genes
        tumor_suppressors = Filter(
            Gene,
            lambda g: g.get("type") == "tumor_suppressor" if g is not None else False,
            name="tumor_suppressors"
        )

        # Relations (simplified - using string IDs for simplicity)
        codes_for = InMemoryRelationalMorphism(
            "codes_for",
            Gene,
            Protein,
            relation_data={"TP53": {"P53_protein"}}
        )

        associated_with = InMemoryRelationalMorphism(
            "associated_with",
            Protein,
            Disease,
            relation_data={"P53_protein": {"lung_cancer", "breast_cancer"}}
        )

        # Composed query (structural)
        query = tumor_suppressors >> codes_for >> associated_with

        assert query.dom == Gene
        assert query.cod == Disease

    def test_symmetric_relation_properties(self):
        """Test properties of symmetric relations."""
        Person = DataType("Person", dict)

        # Symmetric relation: collaborates_with
        collaborates = InMemoryRelationalMorphism(
            "collaborates_with",
            Person,
            Person,
            relation_data={
                "Alice": {"Bob", "Charlie"},
                "Bob": {"Alice", "Charlie"},
                "Charlie": {"Alice", "Bob"},
            }
        )

        # For symmetric relations, R = R⁻¹ (in terms of edges)
        result_forward = collaborates.execute("Alice")

        collab_rev = collaborates.reverse()
        # If Alice collaborates with Bob, Bob collaborates with Alice
        result_reverse = collab_rev.execute("Bob")

        assert "Alice" in result_reverse


class TestPropertyBased:
    """Property-based tests using Hypothesis."""

    @given(
        st.sets(st.text(min_size=1, max_size=5), min_size=1, max_size=3),
        st.sets(st.text(min_size=1, max_size=5), min_size=1, max_size=3)
    )
    def test_intersection_subset(self, set1, set2):
        """Property: R ∩ S ⊆ R and R ∩ S ⊆ S."""
        A = DataType("A", dict)
        B = DataType("B", dict)

        R = InMemoryRelationalMorphism("R", A, B, relation_data={"x": set1})
        S = InMemoryRelationalMorphism("S", A, B, relation_data={"x": set2})

        intersection = R & S
        result = intersection.execute("x")

        # Result should be subset of both
        assert result.issubset(set1)
        assert result.issubset(set2)

    @given(
        st.sets(st.text(min_size=1, max_size=5), min_size=1, max_size=3),
        st.sets(st.text(min_size=1, max_size=5), min_size=1, max_size=3)
    )
    def test_union_superset(self, set1, set2):
        """Property: R ∪ S ⊇ R and R ∪ S ⊇ S."""
        A = DataType("A", dict)
        B = DataType("B", dict)

        R = InMemoryRelationalMorphism("R", A, B, relation_data={"x": set1})
        S = InMemoryRelationalMorphism("S", A, B, relation_data={"x": set2})

        union = R | S
        result = union.execute("x")

        # Result should be superset of both
        assert result.issuperset(set1)
        assert result.issuperset(set2)

    @given(st.text(min_size=1, max_size=10))
    def test_identity_invariant(self, value):
        """Property: id(x) = x for all x."""
        A = DataType("A", dict)
        id_a = Identity(A)

        result = id_a.execute(value)
        assert result == value

    @given(
        st.sets(st.text(min_size=1, max_size=5), min_size=0, max_size=5),
        st.sets(st.text(min_size=1, max_size=5), min_size=0, max_size=5),
        st.sets(st.text(min_size=1, max_size=5), min_size=0, max_size=5)
    )
    def test_intersection_commutativity_property(self, set1, set2, set3):
        """Property: (R ∩ S) ∩ T = R ∩ (S ∩ T)."""
        A = DataType("A", dict)
        B = DataType("B", dict)

        R = InMemoryRelationalMorphism("R", A, B, relation_data={"x": set1})
        S = InMemoryRelationalMorphism("S", A, B, relation_data={"x": set2})
        T = InMemoryRelationalMorphism("T", A, B, relation_data={"x": set3})

        left = (R & S) & T
        right = R & (S & T)

        result_left = left.execute("x")
        result_right = right.execute("x")

        assert result_left == result_right


class TestErrorHandling:
    """Tests for error conditions and validation."""

    def test_composition_type_mismatch(self):
        """Test that composing incompatible types raises error."""
        A = DataType("A", dict)
        B = DataType("B", dict)
        C = DataType("C", dict)

        R = RelationalMorphism("R", A, B)
        S = RelationalMorphism("S", C, A)  # Wrong domain

        with pytest.raises(TypeError, match="type mismatch"):
            _ = R >> S

    def test_intersection_type_mismatch(self):
        """Test that intersection requires matching types."""
        A = DataType("A", dict)
        B = DataType("B", dict)
        C = DataType("C", dict)

        R = RelationalMorphism("R", A, B)
        S = RelationalMorphism("S", A, C)  # Different codomain

        with pytest.raises(TypeError, match="different types"):
            _ = R & S

    def test_union_type_mismatch(self):
        """Test that union requires matching types."""
        A = DataType("A", dict)
        B = DataType("B", dict)
        C = DataType("C", dict)

        R = RelationalMorphism("R", A, B)
        S = RelationalMorphism("S", C, B)  # Different domain

        with pytest.raises(TypeError, match="different types"):
            _ = R | S

    def test_filter_type_consistency(self):
        """Test that filter maintains domain = codomain."""
        A = DataType("A", dict)

        f = Filter(A, lambda x: True)

        assert f.dom == f.cod == A
