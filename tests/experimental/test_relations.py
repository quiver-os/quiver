"""
Tests for bicategories of relations.

Verifies that relational morphisms satisfy categorical laws and compose correctly.
"""

import pytest

from quiver.core.types import DataType
from quiver.experimental.relations import (
    RelationalMorphism,
    Cardinality,
    FrobeniusStructure,
    RelationalOlog,
)


class TestRelationalMorphism:
    """Tests for RelationalMorphism."""

    def test_creation(self):
        """Test creating a relational morphism."""
        Gene = DataType("Gene", dict)
        Protein = DataType("Protein", dict)

        codes_for = RelationalMorphism(
            "codes_for",
            Gene,
            Protein,
            cardinality=Cardinality.ONE_TO_MANY
        )

        assert codes_for.name == "codes_for"
        assert codes_for.dom == Gene
        assert codes_for.cod == Protein
        assert codes_for.cardinality == Cardinality.ONE_TO_MANY

    def test_dagger(self):
        """Test that dagger operation reverses domain and codomain."""
        A = DataType("A", int)
        B = DataType("B", int)

        R = RelationalMorphism("R", A, B, cardinality=Cardinality.ONE_TO_MANY)
        R_dagger = R.dagger()

        assert R_dagger.dom == B
        assert R_dagger.cod == A
        assert R_dagger.name == "R⁻¹"  # Changed from † to ⁻¹
        assert R_dagger.cardinality == Cardinality.MANY_TO_ONE

    def test_dagger_involution(self):
        """Test that (R†)† = R."""
        A = DataType("A", int)
        B = DataType("B", int)

        R = RelationalMorphism("R", A, B, cardinality=Cardinality.MANY_TO_MANY)
        R_double_dagger = R.dagger().dagger()

        assert R_double_dagger.dom == R.dom
        assert R_double_dagger.cod == R.cod
        assert R_double_dagger.cardinality == R.cardinality

    def test_composition(self):
        """Test that relational morphisms compose via >>."""
        Gene = DataType("Gene", dict)
        Protein = DataType("Protein", dict)
        Disease = DataType("Disease", dict)

        codes_for = RelationalMorphism(
            "codes_for", Gene, Protein, cardinality=Cardinality.ONE_TO_MANY
        )
        associated_with = RelationalMorphism(
            "associated_with", Protein, Disease, cardinality=Cardinality.MANY_TO_MANY
        )

        gene_to_disease = codes_for >> associated_with

        assert isinstance(gene_to_disease, RelationalMorphism)
        assert gene_to_disease.dom == Gene
        assert gene_to_disease.cod == Disease
        assert gene_to_disease.cardinality == Cardinality.MANY_TO_MANY

    def test_composition_associativity(self):
        """Test that (f >> g) >> h == f >> (g >> h)."""
        A = DataType("A", int)
        B = DataType("B", int)
        C = DataType("C", int)
        D = DataType("D", int)

        f = RelationalMorphism("f", A, B)
        g = RelationalMorphism("g", B, C)
        h = RelationalMorphism("h", C, D)

        left = (f >> g) >> h
        right = f >> (g >> h)

        assert left.dom == right.dom
        assert left.cod == right.cod


class TestFrobeniusStructure:
    """Tests for Frobenius structure."""

    def test_diagonal(self):
        """Test diagonal morphism creation."""
        A = DataType("A", int)
        delta = FrobeniusStructure.diagonal(A)

        assert delta.dom == A
        assert delta.cod == A @ A
        assert delta.cardinality == Cardinality.ONE_TO_MANY

    def test_codiagonal(self):
        """Test codiagonal morphism creation."""
        A = DataType("A", int)
        nabla = FrobeniusStructure.codiagonal(A)

        assert nabla.dom == A @ A
        assert nabla.cod == A
        assert nabla.cardinality == Cardinality.MANY_TO_ONE

    def test_separability(self):
        """Test separability law: Δ∇ composes to identity-like."""
        A = DataType("A", int)

        delta = FrobeniusStructure.diagonal(A)
        nabla = FrobeniusStructure.codiagonal(A)
        composition = delta >> nabla

        assert composition.dom == A
        assert composition.cod == A
        assert FrobeniusStructure.verify_separability(A)


class TestRelationalOlog:
    """Tests for RelationalOlog."""

    def test_creation(self):
        """Test olog creation."""
        olog = RelationalOlog("TestOlog", "Test description")

        assert olog.name == "TestOlog"
        assert olog.description == "Test description"
        assert len(olog.types) == 0
        assert len(olog.relations) == 0

    def test_add_types(self):
        """Test adding types."""
        olog = RelationalOlog("TestOlog")

        gene = olog.add_type("Gene", dict)
        protein = olog.add_type("Protein", dict)

        assert "Gene" in olog.types
        assert "Protein" in olog.types
        assert olog.types["Gene"] == gene

    def test_add_relation(self):
        """Test adding relations."""
        olog = RelationalOlog("TestOlog")
        olog.add_type("Gene", dict)
        olog.add_type("Protein", dict)

        codes_for = olog.add_relation(
            "codes_for", "Gene", "Protein", cardinality=Cardinality.ONE_TO_MANY
        )

        assert "codes_for" in olog.relations
        assert codes_for.dom == olog.types["Gene"]
        assert codes_for.cod == olog.types["Protein"]

    def test_compose(self):
        """Test composing relations."""
        olog = RelationalOlog("TestOlog")
        olog.add_type("Gene", dict)
        olog.add_type("Protein", dict)
        olog.add_type("Disease", dict)

        olog.add_relation("codes_for", "Gene", "Protein")
        olog.add_relation("associated_with", "Protein", "Disease")

        gene_to_disease = olog.compose("codes_for", "associated_with")

        assert isinstance(gene_to_disease, RelationalMorphism)
        assert gene_to_disease.dom == olog.types["Gene"]
        assert gene_to_disease.cod == olog.types["Disease"]

    def test_to_fol(self):
        """Test first-order logic export."""
        olog = RelationalOlog("TestOlog")
        olog.add_type("Gene", dict)
        olog.add_type("Protein", dict)
        olog.add_relation("codes_for", "Gene", "Protein")

        fol = olog.to_first_order_logic()

        assert "∃x. Gene(x)" in fol
        assert "∃x. Protein(x)" in fol
        assert "codes_for(x,y)" in fol


class TestBiomedicalIntegration:
    """Integration test for biomedical knowledge graph."""

    def test_biomedical_kg(self):
        """Test complete biomedical knowledge graph workflow."""
        bio_kg = RelationalOlog("BiomedicalKG")

        # Add types
        bio_kg.add_type("Gene", dict)
        bio_kg.add_type("Protein", dict)
        bio_kg.add_type("Disease", dict)
        bio_kg.add_type("Drug", dict)

        # Add relations
        bio_kg.add_relation("codes_for", "Gene", "Protein", Cardinality.ONE_TO_MANY)
        bio_kg.add_relation("associated_with", "Protein", "Disease", Cardinality.MANY_TO_MANY)
        bio_kg.add_relation("treats", "Drug", "Disease", Cardinality.MANY_TO_MANY)

        # Test Gene → Disease
        gene_to_disease = bio_kg.compose("codes_for", "associated_with")
        assert gene_to_disease.dom == bio_kg.types["Gene"]
        assert gene_to_disease.cod == bio_kg.types["Disease"]

        # Test precision medicine query: Gene → Disease → Drug
        treats_inverse = bio_kg.relations["treats"].dagger()
        gene_to_drug = (
            bio_kg.relations["codes_for"] >>
            bio_kg.relations["associated_with"] >>
            treats_inverse
        )
        assert gene_to_drug.dom == bio_kg.types["Gene"]
        assert gene_to_drug.cod == bio_kg.types["Drug"]
