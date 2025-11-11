# Ontology Integration: Relational Ologs vs owlready2

**Date**: 2025-11-09
**Status**: Analysis Complete

## Executive Summary

**TL;DR**: Relational ologs and owlready2 are **highly complementary** - they solve different problems at different layers:

- **owlready2**: Loads and reasons over OWL ontologies (Gene Ontology, Disease Ontology, etc.)
- **Relational ologs**: Composes those ontologies into queryable knowledge graphs

**Recommendation**: **Keep both, integrate them**. Use owlready2 to load ontologies, then wrap them in relational ologs for compositional queries.

---

## Current State

### owlready2 Integration Status

**Location**: Optional dependency (`pyproject.toml`)

```toml
[project.optional-dependencies]
ontology = [
    "owlready2>=0.46",
    "pronto>=2.5.0",
    "rdflib>=7.0.0",
]
```

**Implementation Status**:
- ✅ Listed as dependency
- ⏸️ **Not yet implemented** - just an `OntologyAlignment` placeholder class
- 🎯 **Roadmap item**: "OWL/OBO ontology integration" marked as deferred

**What owlready2 provides** (when integrated):
```python
from owlready2 import get_ontology

# Load Gene Ontology
go = get_ontology("http://purl.obolibrary.org/obo/go.owl").load()

# Access classes and individuals
biological_process = go.search_one(iri="*GO_0008150")

# OWL reasoning
go.sync_reasoner()

# Query via SPARQL
results = go.world.sparql("""
    SELECT ?gene ?disease
    WHERE { ?gene rdf:type :Gene . ... }
""")
```

### Relational Ologs (Just Built!)

**Location**: `src/quiver/experimental/relations/olog.py`

**What it provides**:
```python
from quiver.experimental.relations import RelationalOlog, Cardinality

# Create compositional knowledge graph
bio_kg = RelationalOlog("BiomedicalKG")

# Add types (from ontologies)
bio_kg.add_type("Gene", dict, uri="http://purl.obolibrary.org/obo/SO_0000704")
bio_kg.add_type("Disease", dict, uri="http://purl.obolibrary.org/obo/DOID_4")

# Add relations (many-to-many!)
bio_kg.add_relation(
    "associated_with",
    "Gene",
    "Disease",
    cardinality=Cardinality.MANY_TO_MANY
)

# Compose queries with >> operator
gene_to_disease = bio_kg.compose("codes_for", "associated_with")

# Optimize automatically
optimized = optimize(gene_to_disease)
```

---

## Comparison Table

| Aspect | owlready2 | Relational Ologs | Winner |
|--------|-----------|------------------|--------|
| **Load OWL/OBO files** | ✅ Yes (mature, battle-tested) | ❌ No | owlready2 |
| **OWL reasoning** | ✅ Yes (pellet, hermit) | ❌ No | owlready2 |
| **SPARQL queries** | ✅ Yes | ❌ No | owlready2 |
| **Semantic validation** | ✅ Yes (OWL constraints) | ⚠️ Partial (type checking) | owlready2 |
| **Compositional queries** | ❌ No (SPARQL only) | ✅ Yes (>> operator) | **Relational ologs** |
| **Many-to-many relations** | ⚠️ Via object properties | ✅ Native (cardinality tracking) | **Relational ologs** |
| **Query optimization** | ❌ No | ✅ Yes (via TwoMorphisms) | **Relational ologs** |
| **Type-safe composition** | ❌ No | ✅ Yes (at composition time) | **Relational ologs** |
| **Dagger operation** | ❌ No | ✅ Yes (R†) | **Relational ologs** |
| **Cost tracking** | ❌ No | ✅ Yes | **Relational ologs** |
| **Integration with Quiver** | ⚠️ Not yet | ✅ Yes (extends Morphism) | **Relational ologs** |

---

## Key Differences

### 1. Purpose

**owlready2**: Ontology **reasoning** system
- Load OWL/OBO ontologies
- Classify instances
- Check consistency
- Infer new facts
- Standards-compliant (OWL 2)

**Relational ologs**: Ontology **composition** system
- Represent ontologies as categories
- Compose relations via >>
- Optimize queries automatically
- Track cardinality and cost
- Categorical foundations

### 2. Query Style

**owlready2 (SPARQL)**:
```python
# SPARQL query
results = go.world.sparql("""
    SELECT ?gene ?protein ?disease
    WHERE {
        ?gene :codes_for ?protein .
        ?protein :associated_with ?disease .
    }
""")
```

**Relational ologs (Composition)**:
```python
# Compositional query
gene_to_disease = (
    bio_kg.relations["codes_for"] >>
    bio_kg.relations["associated_with"]
)

# Automatically optimized!
results = gene_to_disease.execute(gene_id)
```

### 3. Relation Representation

**owlready2 (Object Properties)**:
```python
class Gene(Thing):
    namespace = ontology

class codes_for(ObjectProperty):
    domain = [Gene]
    range = [Protein]
    # Only represents structure, not computation
```

**Relational ologs (RelationalMorphism)**:
```python
codes_for = RelationalMorphism(
    "codes_for",
    Gene,
    Protein,
    cardinality=Cardinality.ONE_TO_MANY,
    cost=10.0,  # API call cost
    latency=500.0  # Expected latency
)

# Can execute, compose, optimize
result = codes_for.execute(gene_data)
```

---

## How They Complement Each Other

### Perfect Integration Strategy

**Use owlready2 for**:
1. Loading ontologies (GO, DO, OMOP, etc.)
2. OWL reasoning (classification, consistency)
3. Semantic validation
4. Standards compliance

**Use relational ologs for**:
1. Wrapping ontologies as RelationalMorphisms
2. Compositional queries across ontologies
3. Automatic optimization
4. Cost tracking and execution
5. Integration with Quiver pipelines

### Proposed Integration

```python
# src/quiver/experimental/relations/owl_integration.py

from owlready2 import get_ontology
from quiver.experimental.relations import RelationalOlog, Cardinality

class OWLRelationalOlog(RelationalOlog):
    """
    Bridge between OWL ontologies and relational ologs.

    Loads OWL/OBO files via owlready2, then wraps them
    as RelationalMorphisms for compositional queries.
    """

    def __init__(self, name: str, owl_iri: str):
        super().__init__(name)

        # Load OWL ontology via owlready2
        self.owl = get_ontology(owl_iri).load()

    def add_owl_class(self, class_name: str):
        """Add OWL class as Quiver type."""
        owl_class = self.owl.search_one(label=class_name)

        # Extract URI and metadata
        uri = owl_class.iri
        description = owl_class.comment[0] if owl_class.comment else ""

        return self.add_type(
            class_name,
            dict,
            uri=uri,
            description=description
        )

    def add_owl_object_property(self, property_name: str):
        """Add OWL object property as RelationalMorphism."""
        prop = self.owl.search_one(label=property_name)

        # Extract domain and range
        domain_class = prop.domain[0] if prop.domain else None
        range_class = prop.range[0] if prop.range else None

        if not domain_class or not range_class:
            raise ValueError(f"Property {property_name} lacks domain or range")

        # Determine cardinality from OWL restrictions
        cardinality = self._infer_cardinality(prop)

        return self.add_relation(
            property_name,
            domain_class.label[0],
            range_class.label[0],
            cardinality=cardinality
        )

    def _infer_cardinality(self, prop) -> Cardinality:
        """Infer cardinality from OWL restrictions."""
        # Check for functional property (1:1 or N:1)
        if prop.is_functional_for:
            return Cardinality.MANY_TO_ONE

        # Check for inverse functional (1:1 or 1:N)
        if prop.inverse_property and prop.inverse_property.is_functional_for:
            return Cardinality.ONE_TO_MANY

        # Default: many-to-many
        return Cardinality.MANY_TO_MANY

    def reason(self):
        """Run OWL reasoner before querying."""
        self.owl.sync_reasoner()


# Usage Example
bio_kg = OWLRelationalOlog(
    "BiomedicalKG",
    "http://purl.obolibrary.org/obo/go.owl"
)

# Add classes from OWL
bio_kg.add_owl_class("Gene")
bio_kg.add_owl_class("Protein")

# Add properties from OWL
bio_kg.add_owl_object_property("codes_for")

# Run reasoner to infer facts
bio_kg.reason()

# Now use Quiver's compositional queries!
gene_to_protein = bio_kg.relations["codes_for"]
optimized = optimize(gene_to_protein)
```

---

## What to Keep from owlready2

### Must Keep

1. **OWL/OBO File Loading**
   - Gene Ontology (GO)
   - Disease Ontology (DO)
   - OMOP vocabulary
   - Any standards-compliant ontology

2. **OWL Reasoning**
   - Classification (is-a hierarchies)
   - Consistency checking
   - Property chain inference
   - Inverse properties

3. **SPARQL Support**
   - Complex graph queries
   - Standards compliance
   - Interoperability with other tools

4. **Semantic Validation**
   - OWL constraints (cardinality, range, domain)
   - Data property types
   - Class restrictions

### Can Replace with Relational Ologs

1. **Compositional Queries**
   - Multi-hop queries
   - Join optimization
   - Type-safe composition

2. **Cost Tracking**
   - API call costs
   - Latency estimation
   - Resource usage

3. **Execution Model**
   - Direct execution of relations
   - Integration with Quiver pipelines
   - Caching and memoization

---

## Migration Strategy

### Phase 1: Keep Both (Current)

```python
# Use owlready2 for loading
from owlready2 import get_ontology
go = get_ontology("go.owl").load()

# Use relational ologs for queries
from quiver.experimental.relations import RelationalOlog
bio_kg = RelationalOlog("BiomedicalKG")
```

### Phase 2: Integration (Next 2-3 weeks)

Create `OWLRelationalOlog` bridge class:

```python
from quiver.experimental.relations.owl_integration import OWLRelationalOlog

# Automatically loads OWL and creates relational olog
bio_kg = OWLRelationalOlog.from_owl("go.owl")

# OWL reasoning
bio_kg.reason()

# Quiver composition
gene_to_disease = bio_kg.compose("codes_for", "associated_with")
```

### Phase 3: Feature Parity (Months 2-3)

Decide which features to keep in each:

**owlready2** (ontology reasoning):
- OWL file I/O
- Reasoner integration
- SPARQL endpoint
- Semantic validation

**Relational ologs** (query composition):
- Compositional queries
- Automatic optimization
- Cost tracking
- Quiver integration

---

## Recommendation

### ✅ Keep Both - They're Complementary

**owlready2 excels at**:
- Loading standard ontologies
- OWL reasoning and inference
- Semantic validation
- Standards compliance

**Relational ologs excel at**:
- Compositional queries
- Type-safe composition
- Automatic optimization
- Integration with Quiver pipelines

### 🎯 Integration Approach

1. **Short-term (Week 2)**:
   - Create `OWLRelationalOlog` bridge class
   - Load GO/DO via owlready2
   - Wrap as relational olog

2. **Medium-term (Month 2)**:
   - Implement concrete `execute_impl()` using owlready2 queries
   - Add SPARQL → relational olog translation
   - Property-based tests for roundtrip

3. **Long-term (Month 3+)**:
   - Evaluate if owlready2 can be internalized
   - Consider pure categorical implementation
   - Maintain OWL compatibility

---

## Code Example: Best of Both Worlds

```python
from owlready2 import get_ontology
from quiver.experimental.relations import RelationalOlog, Cardinality

# Load ontology via owlready2 (best tool for this)
go = get_ontology("http://purl.obolibrary.org/obo/go.owl").load()
do = get_ontology("http://purl.obolibrary.org/obo/doid.owl").load()

# Run OWL reasoner (owlready2's strength)
go.sync_reasoner()
do.sync_reasoner()

# Create relational olog (Quiver's strength)
bio_kg = RelationalOlog("BiomedicalKG")

# Add types from OWL classes
for cls in go.classes():
    bio_kg.add_type(
        cls.label[0] if cls.label else cls.name,
        dict,
        uri=cls.iri
    )

# Add relations from OWL object properties
for prop in go.object_properties():
    domain = prop.domain[0].label[0] if prop.domain else None
    range = prop.range[0].label[0] if prop.range else None

    if domain and range:
        bio_kg.add_relation(
            prop.label[0] if prop.label else prop.name,
            domain,
            range,
            cardinality=Cardinality.MANY_TO_MANY
        )

# Now use Quiver's compositional queries!
gene_to_disease = bio_kg.compose("participates_in", "associated_with")

# Automatic optimization via TwoMorphisms
optimized = optimize(gene_to_disease)

# Type-safe execution
result = optimized.execute(gene_data)
```

---

## Conclusion

**Don't replace owlready2 - integrate with it!**

The combination gives you:
- ✅ Standards-compliant OWL loading (owlready2)
- ✅ Semantic reasoning (owlready2)
- ✅ Compositional queries (relational ologs)
- ✅ Automatic optimization (relational ologs)
- ✅ Type-safe composition (relational ologs)
- ✅ Cost tracking (relational ologs)

This is the **best of both worlds**: use owlready2 as the ontology engine, relational ologs as the query composer.
