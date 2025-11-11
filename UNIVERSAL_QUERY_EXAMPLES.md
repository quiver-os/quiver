# Universal Query Interface: Mixed Infrastructure Examples

**The Vision**: Write queries once in the bicategory algebra, execute anywhere.

---

## The Problem

Today's data landscape is fragmented:
- Clinical data in PostgreSQL
- Biological pathways in Neo4j
- Drug data from REST APIs
- Literature from SPARQL endpoints
- Real-time data from GraphQL

**Traditional approach**: Write separate queries for each system, manually join results.

**Quiver approach**: One query language, automatic compilation and federation.

---

## Example 1: Single Backend Compilation

### Same Query, Different Backends

```python
from quiver.experimental.relations import Query
from quiver.backends import PostgreSQL, Neo4j, SPARQL

# Define the query (backend-agnostic)
query = (
    Filter(Gene, lambda g: g["chromosome"] == "17") >>
    codes_for >>
    associated_with
)

# Compile to PostgreSQL
postgres_query = query.compile(PostgreSQL)
print(postgres_query)
# Output:
# SELECT DISTINCT d.disease_id, d.disease_name
# FROM genes g
# JOIN gene_protein gp ON g.gene_id = gp.gene_id
# JOIN protein_disease pd ON gp.protein_id = pd.protein_id
# JOIN diseases d ON pd.disease_id = d.disease_id
# WHERE g.chromosome = '17'

# Compile to Neo4j Cypher
neo4j_query = query.compile(Neo4j)
print(neo4j_query)
# Output:
# MATCH (g:Gene)-[:CODES_FOR]->(p:Protein)-[:ASSOCIATED_WITH]->(d:Disease)
# WHERE g.chromosome = '17'
# RETURN DISTINCT d

# Compile to SPARQL
sparql_query = query.compile(SPARQL)
print(sparql_query)
# Output:
# PREFIX bio: <http://bio.example.org/>
# SELECT DISTINCT ?disease WHERE {
#   ?gene bio:chromosome "17" .
#   ?gene bio:codesFor ?protein .
#   ?protein bio:associatedWith ?disease .
# }
```

### Backend Configuration

```python
from quiver.backends import configure_backend

# Configure PostgreSQL backend
configure_backend(PostgreSQL(
    host="clinicaldb.hospital.org",
    database="clinical_data",
    schema_mapping={
        Gene: "genes",
        Protein: "proteins",
        Disease: "diseases",
        "codes_for": ("gene_protein", "gene_id", "protein_id"),
        "associated_with": ("protein_disease", "protein_id", "disease_id")
    }
))

# Configure Neo4j backend
configure_backend(Neo4j(
    uri="bolt://pathwaydb.research.org:7687",
    node_labels={
        Gene: "Gene",
        Protein: "Protein",
        Pathway: "Pathway"
    },
    relationship_types={
        "participates_in": "PARTICIPATES_IN",
        "regulates": "REGULATES"
    }
))

# Configure SPARQL endpoint
configure_backend(SPARQL(
    endpoint="https://bio2rdf.org/sparql",
    prefixes={
        "bio": "http://bio2rdf.org/",
        "uniprot": "http://purl.uniprot.org/core/"
    }
))
```

---

## Example 2: Mixed Backend Federation

### Scenario: Precision Medicine Query

**Data sources**:
- Patient genomics → PostgreSQL (hospital database)
- Protein pathways → Neo4j (pathway database)
- Drug targets → REST API (pharmaceutical database)
- Clinical trials → GraphQL (trials.gov)
- Literature evidence → SPARQL (PubMed RDF)

```python
from quiver.experimental.relations import (
    RelationalMorphism,
    Filter,
    Identity
)
from quiver.backends import PostgreSQL, Neo4j, RestAPI, GraphQL, SPARQL

# ============================================================================
# Define data sources (each backed by different system)
# ============================================================================

# PostgreSQL: Patient genomic variants
patient_variants = RelationalMorphism(
    "has_variant",
    Patient, Variant,
    backend=PostgreSQL("clinicaldb.hospital.org")
)

variant_to_gene = RelationalMorphism(
    "affects_gene",
    Variant, Gene,
    backend=PostgreSQL("clinicaldb.hospital.org")
)

# Neo4j: Biological pathways
gene_to_protein = RelationalMorphism(
    "codes_for",
    Gene, Protein,
    backend=Neo4j("bolt://pathwaydb.research.org:7687")
)

protein_to_pathway = RelationalMorphism(
    "participates_in",
    Protein, Pathway,
    backend=Neo4j("bolt://pathwaydb.research.org:7687")
)

# REST API: Drug-target interactions
pathway_to_drug = RelationalMorphism(
    "targeted_by",
    Pathway, Drug,
    backend=RestAPI(
        base_url="https://api.drugbank.com/v1",
        endpoint="/pathways/{pathway_id}/drugs",
        auth_token="..."
    )
)

# GraphQL: Clinical trials
drug_to_trial = RelationalMorphism(
    "tested_in",
    Drug, ClinicalTrial,
    backend=GraphQL(
        endpoint="https://clinicaltrials.gov/graphql",
        query_template="""
        query DrugTrials($drugId: ID!) {
          drug(id: $drugId) {
            trials {
              nctId
              title
              status
              phase
            }
          }
        }
        """
    )
)

# SPARQL: Literature evidence
drug_to_publications = RelationalMorphism(
    "mentioned_in",
    Drug, Publication,
    backend=SPARQL("https://pubmed.ncbi.nlm.nih.gov/sparql")
)

# ============================================================================
# Compose the query (backend-agnostic!)
# ============================================================================

precision_medicine_query = (
    patient_variants >>           # PostgreSQL
    variant_to_gene >>            # PostgreSQL
    gene_to_protein >>            # Neo4j (automatic federation!)
    protein_to_pathway >>         # Neo4j
    pathway_to_drug >>            # REST API (automatic conversion!)
    drug_to_trial                 # GraphQL (automatic conversion!)
)

# Execute for a specific patient
patient_id = "P12345"
recommended_trials = precision_medicine_query.execute(patient_id)

# Quiver automatically:
# 1. Compiles PostgreSQL portion to SQL
# 2. Compiles Neo4j portion to Cypher
# 3. Fetches from REST API
# 4. Queries GraphQL endpoint
# 5. Joins results across boundaries
# 6. Returns unified result

print(recommended_trials)
# [
#   ClinicalTrial(nct_id="NCT12345", title="PARP inhibitor for BRCA mutations", phase="III"),
#   ClinicalTrial(nct_id="NCT67890", title="Combination therapy study", phase="II"),
#   ...
# ]
```

### Execution Plan (Automatic)

```python
# Quiver generates this execution plan automatically:

plan = precision_medicine_query.explain()
print(plan)

# Output:
# Execution Plan:
# ==============
#
# Stage 1 (PostgreSQL @ clinicaldb.hospital.org):
#   SELECT DISTINCT g.gene_id, g.gene_symbol
#   FROM patient_variants pv
#   JOIN variants v ON pv.variant_id = v.variant_id
#   JOIN variant_genes vg ON v.variant_id = vg.variant_id
#   JOIN genes g ON vg.gene_id = g.gene_id
#   WHERE pv.patient_id = 'P12345'
#
#   → Materialized: 15 genes
#
# Stage 2 (Neo4j @ bolt://pathwaydb.research.org:7687):
#   MATCH (g:Gene)-[:CODES_FOR]->(p:Protein)-[:PARTICIPATES_IN]->(pw:Pathway)
#   WHERE g.gene_id IN $gene_ids  // From Stage 1
#   RETURN DISTINCT pw.pathway_id, pw.pathway_name
#
#   → Materialized: 42 pathways
#
# Stage 3 (REST @ https://api.drugbank.com/v1):
#   Parallel requests:
#     GET /pathways/PW001/drugs
#     GET /pathways/PW002/drugs
#     ... (42 requests, batched in groups of 10)
#
#   → Materialized: 127 drugs
#
# Stage 4 (GraphQL @ https://clinicaltrials.gov/graphql):
#   Batched query:
#     query {
#       d1: drug(id: "DB00001") { trials { ... } }
#       d2: drug(id: "DB00002") { trials { ... } }
#       ... (127 drugs, batched in groups of 50)
#     }
#
#   → Final result: 23 active trials
```

---

## Example 3: Evidence Fusion Across Sources

### High-Confidence Drug Repurposing

```python
# Query multiple evidence sources, intersect for high confidence

# Source 1: Curated databases (PostgreSQL)
curated_associations = RelationalMorphism(
    "curated_association",
    Protein, Disease,
    backend=PostgreSQL("curateddb.org")
)

# Source 2: Text mining (REST API)
mined_associations = RelationalMorphism(
    "mined_association",
    Protein, Disease,
    backend=RestAPI(
        base_url="https://api.pubtator.org",
        endpoint="/protein/{protein_id}/diseases"
    )
)

# Source 3: AI predictions (GraphQL)
predicted_associations = RelationalMorphism(
    "predicted_association",
    Protein, Disease,
    backend=GraphQL(
        endpoint="https://api.deepmind.org/alphafold/diseases"
    )
)

# High confidence = intersection of all three sources
high_confidence = (
    curated_associations &
    mined_associations &
    predicted_associations
)

# Find drugs for high-confidence disease associations
drug_candidates = (
    gene_to_protein >>
    high_confidence >>  # Only diseases found by ALL three sources
    treats.reverse()     # Disease → Drug
)

results = drug_candidates.execute("BRCA1")
```

### Union for Comprehensive Search

```python
# Comprehensive = union of all sources
comprehensive = (
    curated_associations |
    mined_associations |
    predicted_associations
)

# With metadata tracking which source(s) found each association
comprehensive_with_provenance = comprehensive.with_provenance()

results = comprehensive_with_provenance.execute("TP53_protein")
# [
#   {
#     "disease": "lung_cancer",
#     "sources": ["curated", "mined", "predicted"],  # All three
#     "confidence": "high"
#   },
#   {
#     "disease": "colon_cancer",
#     "sources": ["curated", "mined"],  # Two sources
#     "confidence": "medium"
#   },
#   {
#     "disease": "rare_syndrome_X",
#     "sources": ["predicted"],  # Only AI
#     "confidence": "low"
#   }
# ]
```

---

## Example 4: Real-Time + Historical Data

### Combining Streaming and Batch Sources

```python
from quiver.backends import Kafka, Snowflake

# Historical patient data (data warehouse)
historical_treatments = RelationalMorphism(
    "received_treatment",
    Patient, Treatment,
    backend=Snowflake(
        account="hospital.snowflakecomputing.com",
        warehouse="ANALYTICS_WH",
        database="CLINICAL_DATA"
    )
)

# Real-time monitoring (streaming)
current_vitals = RelationalMorphism(
    "has_vitals",
    Patient, VitalSigns,
    backend=Kafka(
        bootstrap_servers=["kafka1.hospital.org:9092"],
        topic="patient-vitals",
        window="5m"  # 5-minute tumbling window
    )
)

# Combine historical context with real-time data
patient_context = (
    historical_treatments @  # Tensor product (parallel)
    current_vitals
)

# Filter for concerning patterns
concerning_patterns = Filter(
    (Treatment, VitalSigns),
    predicate=lambda data: (
        "anticoagulant" in data[0]["drug_class"] and
        data[1]["blood_pressure"] < 90
    )
)

# Alert query
alerts = (
    patient_context >>
    concerning_patterns
)

# Subscribe to alerts
for alert in alerts.stream():
    print(f"ALERT: {alert}")
    # ALERT: Patient P12345 on anticoagulant with low BP
```

---

## Example 5: Multi-Hop Knowledge Graph Queries

### Semantic Web + Traditional Databases

```python
# SPARQL: Biological ontologies
gene_to_go_term = RelationalMorphism(
    "has_go_annotation",
    Gene, GOTerm,
    backend=SPARQL("http://geneontology.org/sparql")
)

go_term_to_process = RelationalMorphism(
    "part_of_process",
    GOTerm, BiologicalProcess,
    backend=SPARQL("http://geneontology.org/sparql")
)

# PostgreSQL: Disease associations
process_to_disease = RelationalMorphism(
    "implicated_in",
    BiologicalProcess, Disease,
    backend=PostgreSQL("diseasedb.org")
)

# Neo4j: Drug mechanisms
disease_to_drug = RelationalMorphism(
    "treated_by",
    Disease, Drug,
    backend=Neo4j("bolt://drugdb.org:7687")
)

# REST: FDA approval status
drug_to_approval = RelationalMorphism(
    "has_approval",
    Drug, FDAApproval,
    backend=RestAPI("https://api.fda.gov")
)

# Complete knowledge graph traversal
gene_to_approved_drug = (
    gene_to_go_term >>       # SPARQL
    go_term_to_process >>    # SPARQL
    process_to_disease >>    # PostgreSQL (federated join!)
    disease_to_drug >>       # Neo4j (federated join!)
    drug_to_approval >>      # REST API
    Filter(FDAApproval, lambda a: a["status"] == "approved")
)

# Find approved drugs for a gene
results = gene_to_approved_drug.execute("BRCA1")
```

---

## Example 6: Optimization Across Backends

### Automatic Query Optimization

```python
# Original query (inefficient)
inefficient = (
    all_genes >>           # PostgreSQL: 20,000 genes
    codes_for >>           # Neo4j: 20,000 → 100,000 proteins
    associated_with >>     # REST API: 100,000 → 1M diseases
    Filter(Disease, lambda d: d["category"] == "cancer")  # Filter late!
)

# Quiver automatically optimizes using categorical laws
optimized = inefficient.optimize()

# Equivalent optimized query (filter pushed early)
optimized_equivalent = (
    Filter(Gene, lambda g: g["known_cancer_gene"]) >>  # Filter early!
    codes_for >>           # Neo4j: 500 → 2,000 proteins
    associated_with >>     # REST API: 2,000 → 10,000 diseases
    Filter(Disease, lambda d: d["category"] == "cancer")
)

# Execution comparison
print(inefficient.estimate_cost())
# Cost: 1,200,000 rows transferred, 45 seconds

print(optimized.estimate_cost())
# Cost: 12,000 rows transferred, 2 seconds (22.5x faster!)
```

### Backend-Specific Optimizations

```python
# Quiver can push operations to backends that support them

query = (
    relation1 >>
    (relation2 & relation3) >>  # Intersection
    relation4
)

# If backend supports intersection natively:
# PostgreSQL: Compiles to INTERSECT
# Neo4j: Compiles to multiple MATCH clauses with AND
# REST API: Fetches both, intersects in memory
# GraphQL: Uses @include directive if available

# Automatic selection of best strategy per backend
```

---

## Example 7: Caching and Materialization

### Intelligent Caching Across Backends

```python
from quiver.backends import configure_cache

# Configure caching layer
configure_cache(
    backend=Redis("cache.hospital.org:6379"),
    strategy="intelligent",
    ttl={
        "gene_annotations": "1d",     # Stable data: 1 day
        "drug_trials": "1h",          # Dynamic data: 1 hour
        "patient_vitals": "1m",       # Real-time: 1 minute
    }
)

# Queries automatically cache at appropriate boundaries
query = (
    patient_variants >>        # Not cached (patient-specific)
    variant_to_gene >>         # Cached (stable mapping)
    gene_to_protein >>         # Cached (stable)
    protein_to_pathway >>      # Cached (stable)
    pathway_to_drug >>         # Cached with 1h TTL
    drug_to_trial              # Cached with 1h TTL
)

# First execution: Hits all backends
results1 = query.execute("P12345")  # 5.2 seconds

# Second execution: Uses cache where applicable
results2 = query.execute("P12345")  # 0.3 seconds (17x faster!)

# Different patient: Cache reuse for stable relations
results3 = query.execute("P67890")  # 1.8 seconds (partial cache hit)
```

---

## Example 8: Error Handling and Fallbacks

### Resilient Federated Queries

```python
from quiver.backends import fallback

# Primary source (may be unreliable)
primary_drug_data = RelationalMorphism(
    "drug_interactions",
    Drug, Drug,
    backend=RestAPI("https://primary-api.pharma.com")
)

# Backup source
backup_drug_data = RelationalMorphism(
    "drug_interactions",
    Drug, Drug,
    backend=RestAPI("https://backup-api.pharma.com")
)

# Cached/local source
cached_drug_data = RelationalMorphism(
    "drug_interactions",
    Drug, Drug,
    backend=PostgreSQL("local-cache-db")
)

# Configure fallback chain
drug_interactions = fallback(
    primary_drug_data,
    backup_drug_data,
    cached_drug_data
)

# Query with automatic fallback
query = current_medications >> drug_interactions

# Execution:
# 1. Try primary API
# 2. If timeout/error, try backup API
# 3. If still failing, use cached data (with staleness warning)
results = query.execute(patient_meds)
```

---

## Implementation Architecture

### How It Works

```python
class RelationalMorphism:
    """Base class for all relations."""

    def __init__(self, name, dom, cod, backend=None):
        self.name = name
        self.dom = dom
        self.cod = cod
        self.backend = backend or InMemory()  # Default

    def compile(self, target_backend=None):
        """Compile to backend-specific query."""
        backend = target_backend or self.backend
        return backend.compile(self)

    def execute(self, data):
        """Execute query."""
        # If composed from multiple backends, use federation
        if self.requires_federation():
            return self._execute_federated(data)
        else:
            return self.backend.execute(self, data)

    def _execute_federated(self, data):
        """Execute query across multiple backends."""
        plan = self._build_execution_plan()

        results = data
        for stage in plan.stages:
            # Execute stage on appropriate backend
            results = stage.backend.execute(stage.query, results)

            # Materialize if needed
            if stage.materialize:
                results = list(results)

        return results
```

### Backend Interface

```python
class Backend(ABC):
    """Abstract backend interface."""

    @abstractmethod
    def compile(self, morphism: RelationalMorphism) -> str:
        """Compile morphism to backend-specific query."""
        pass

    @abstractmethod
    def execute(self, morphism: RelationalMorphism, data: Any) -> Any:
        """Execute query on this backend."""
        pass

    @abstractmethod
    def supports(self, operation: str) -> bool:
        """Check if backend supports operation natively."""
        pass
```

### Example Backend: PostgreSQL

```python
class PostgreSQLBackend(Backend):
    """PostgreSQL backend."""

    def compile(self, morphism: RelationalMorphism) -> str:
        """Compile to SQL."""
        if isinstance(morphism, SequentialComposition):
            return self._compile_join(morphism)
        elif isinstance(morphism, Intersection):
            return self._compile_intersect(morphism)
        elif isinstance(morphism, Union):
            return self._compile_union(morphism)
        elif isinstance(morphism, Filter):
            return self._compile_where(morphism)
        # ... etc

    def _compile_join(self, comp):
        """Compile composition to JOIN."""
        left_sql = self.compile(comp.left)
        right_sql = self.compile(comp.right)

        return f"""
        SELECT DISTINCT r.*
        FROM ({left_sql}) l
        JOIN ({right_sql}) r ON l.target = r.source
        """
```

---

## Summary

**The Power of Universal Abstraction**:

1. **Write Once, Run Anywhere**: Same query syntax works across PostgreSQL, Neo4j, REST, GraphQL, SPARQL
2. **Automatic Federation**: Seamlessly compose queries across multiple backends
3. **Optimization**: Categorical laws enable provably correct query optimization
4. **Type Safety**: Static type checking across backend boundaries
5. **Resilience**: Built-in fallbacks, caching, and error handling
6. **Provenance**: Track which sources contributed to results

**Next Steps**:
1. Implement backend adapters (PostgreSQL, Neo4j, REST, GraphQL, SPARQL)
2. Build query compiler for each backend
3. Implement federation engine
4. Add caching layer
5. Create optimization rules

The bicategory of relations isn't just elegant math—it's a practical foundation for universal data access! 🚀
