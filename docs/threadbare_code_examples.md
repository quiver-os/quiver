# Threadbare: Concrete Categorical Code Examples

**Purpose:** Show exactly how Threadbare requirements would be implemented categorically in Quiver.

**Status:** Proposed designs for review by fp-purist agent.

---

## Example 1: Neo4j Query as Morphism

### Current Threadbare Code (Imperative)
```python
# import_neo4j.py (current implementation)
def import_organizations_to_neo4j(organizations):
    """Manual Neo4j import with error handling."""
    driver = neo4j.GraphDatabase.driver(uri, auth=(user, password))

    with driver.session() as session:
        with session.begin_transaction() as tx:
            for org in organizations:
                try:
                    cypher = """
                    CREATE (o:Organization {
                        senate_id: $senate_id,
                        name: $name,
                        country: $country
                    })
                    RETURN o
                    """
                    tx.run(cypher, senate_id=org.senate_id, name=org.name, country=org.country)
                except Exception as e:
                    logger.error(f"Failed to import {org.name}: {e}")
                    # Continue with next org

            tx.commit()

    driver.close()
```

### Proposed Quiver Code (Categorical)
```python
from quiver import DataType, Morphism, execute
from quiver.connectors import Neo4jConnection, Neo4jQuery

# Define types
Organization = DataType("Organization", schema={
    "senate_id": str,
    "name": str,
    "country": str,
})

GraphNode = DataType("GraphNode", schema={
    "id": int,
    "labels": list[str],
    "properties": dict,
})

# Create connection (not a morphism - just infrastructure)
neo4j = Neo4jConnection(
    uri="bolt://localhost:7687",
    auth=("neo4j", "password")
)

# Create morphism: Organization → GraphNode
create_org = Neo4jQuery(
    cypher="""
    CREATE (o:Organization {
        senate_id: $senate_id,
        name: $name,
        country: $country
    })
    RETURN o
    """,
    dom=Organization,
    cod=GraphNode,
    connection=neo4j,
)

# Use it in a pipeline
from quiver.morphisms import Transform, Batch

# Fetch from Postgres
fetch_orgs: Query → List[Organization]  # Existing PostgresDB connector

# Transform to Neo4j format (if needed)
prepare_for_neo4j = Transform(
    name="prepare_for_neo4j",
    dom=Organization,
    cod=Organization,
    fn=lambda org: org,  # No-op in this case
)

# Batch import (handles errors per-item)
batch_create = Batch(
    inner=create_org,
    batch_size=100,
    delay_ms=0,
)

# Full pipeline: Query → List[GraphNode]
import_pipeline = fetch_orgs >> batch_create

# Execute
results = execute(import_pipeline, query)
```

**Categorical properties:**
- Type-safe composition: `fetch_orgs: Query → List[Org]` and `batch_create: List[Org] → List[Node]` compose via `>>`
- Error handling: Batch morphism can catch exceptions per-item
- Pure separation: Database query (effectful) separated from transformation (pure)
- Reusable: `create_org` morphism can be reused in other pipelines

---

## Example 2: Conditional Bill Classification

### Threadbare Use Case

1. Classify bill title with GPT-4 → `{label: "anti-trans" | "not-anti-trans" | "ambiguous"}`
2. If ambiguous:
   - Fetch full PDF
   - Parse to text
   - Re-classify with full context
3. Otherwise: Keep initial classification

### Current Approach (Imperative)
```python
def classify_bill(bill):
    """Classify bill with conditional deep analysis."""
    # Step 1: Quick classification
    title_prompt = f"Is this bill anti-trans? Title: {bill.title}"
    response = openai.chat.completions.create(
        model="gpt-4",
        messages=[{"role": "user", "content": title_prompt}],
    )
    classification = parse_classification(response.choices[0].message.content)

    # Step 2: Conditional deep analysis
    if classification.label == "ambiguous":
        # Fetch PDF
        pdf_url = legiscan_api.get_bill_text_url(bill.id)
        pdf_bytes = requests.get(pdf_url).content

        # Parse PDF
        text = parse_pdf(pdf_bytes)

        # Deep classification
        full_prompt = f"Analyze this bill: {text}"
        response = openai.chat.completions.create(
            model="gpt-4",
            messages=[{"role": "user", "content": full_prompt}],
        )
        classification = parse_classification(response.choices[0].message.content)

    return classification
```

### Proposed Quiver Code (Categorical)

**Option A: Direct Conditional**

```python
from quiver import DataType, if_then_else, execute
from quiver.connectors import OpenAI
from quiver.morphisms import Transform

# Types
Bill = DataType("Bill", schema={"id": str, "title": str})
Classification = DataType("Classification", schema={"label": str, "confidence": float})
PDF = DataType("PDF", schema={"bytes": bytes})
Text = DataType("Text", schema={"content": str})

# Morphisms
openai = OpenAI(api_key=...)

# Step 1: Quick classification
classify_title = openai.chat(
    prompt="Is this bill anti-trans? Reply with: anti-trans, not-anti-trans, or ambiguous.\n\nTitle: {title}",
    dom=Bill,
    cod=Classification,
    parser=parse_classification,
)

# Step 2: Deep analysis morphisms
fetch_pdf: Bill → PDF  # From LegiScan API

parse_pdf = Transform(
    name="parse_pdf",
    dom=PDF,
    cod=Text,
    fn=lambda pdf: parse_pdf_bytes(pdf.bytes),
)

classify_full = openai.chat(
    prompt="Analyze this full bill text and classify: {content}",
    dom=Text,
    cod=Classification,
    parser=parse_classification,
)

deep_classify = fetch_pdf >> parse_pdf >> classify_full

# Step 3: Conditional (Problem: need original Bill, not Classification)
# Solution: Thread context through

# Better design: Create (Bill, Classification) pair
with_classification = Transform(
    name="with_classification",
    dom=Bill,
    cod=Bill @ Classification,
    fn=lambda bill: (bill, classify_title.execute(bill)),
)

# Conditional on classification, but has access to Bill
def is_ambiguous(bc):
    bill, classification = bc
    return classification.label == "ambiguous"

def deep_analyze_pair(bc):
    bill, _ = bc
    return deep_classify.execute(bill)

def keep_classification_pair(bc):
    _, classification = bc
    return classification

# Conditional branches
then_branch = Transform(
    name="deep_analyze",
    dom=Bill @ Classification,
    cod=Classification,
    fn=deep_analyze_pair,
)

else_branch = Transform(
    name="keep_classification",
    dom=Bill @ Classification,
    cod=Classification,
    fn=keep_classification_pair,
)

# Full pipeline
classify_with_fallback = with_classification >> if_then_else(
    condition=is_ambiguous,
    then_branch=then_branch,
    else_branch=else_branch,
)

# Execute
classification = execute(classify_with_fallback, bill)
```

**Better API (helper function):**

```python
from quiver.morphisms import conditional_with_context

# Simpler version using helper
classify_with_fallback = conditional_with_context(
    prepare=lambda bill: (bill, classify_title.execute(bill)),
    condition=lambda bc: bc[1].label == "ambiguous",
    then_branch=deep_classify,  # Has access to bill via bc[0]
    else_branch=lambda bc: bc[1],  # Just return classification
)
```

**Categorical properties:**
- Type safety: Both branches have same codomain (Classification)
- Purity: Conditional is effectful (LLM calls), properly tracked via `is_pure=False`
- Composition: Can compose with other morphisms before/after
- Cost tracking: Knows conditional branches have different costs

---

## Example 3: Batch Processing with Rate Limiting

### Threadbare Use Case

Classify 1000 bills with GPT-4:
- Batch size: 100 bills at a time
- Rate limit: 3 requests per second (OpenAI limit)
- Cost tracking: Each call costs $0.01

### Current Approach (Imperative)
```python
def classify_bills_batched(bills):
    """Classify bills with batching and rate limiting."""
    results = []
    batch_size = 100

    for i in range(0, len(bills), batch_size):
        batch = bills[i:i + batch_size]

        for bill in batch:
            # Rate limit
            time.sleep(1/3)  # 3 per second

            # Classify
            response = openai.chat.completions.create(...)
            classification = parse_classification(response)
            results.append(classification)

        # Delay between batches
        if i + batch_size < len(bills):
            time.sleep(1)

    return results
```

### Proposed Quiver Code (Categorical)
```python
from quiver import DataType, execute, Batch, RateLimit
from quiver.connectors import OpenAI

# Types
Bill = DataType("Bill")
Classification = DataType("Classification")

# Single-item classifier
classify_one = openai.chat(
    prompt="Classify: {title}",
    dom=Bill,
    cod=Classification,
)

# Batch with rate limiting
rate_limit = RateLimit(
    max_requests=3,  # 3 requests
    per_seconds=1,   # per second
)

classify_batch = Batch(
    inner=classify_one,
    batch_size=100,
    delay_ms=500,  # 500ms between batches
    rate_limit=rate_limit,
)

# Execute
bills: list[Bill] = [...]  # 1000 bills
classifications = execute(classify_batch, bills)

# Cost tracking
print(f"Total cost: ${classify_one.cost * len(bills)}")
print(f"Executions: {classify_one._execution_count}")
```

**Categorical properties:**
- Functor: `Batch(f): List[A] → List[B]` from `f: A → B`
- Cost accumulation: Total cost = per-item cost × count
- Rate limiting: Effectful (time delays), tracked as `is_pure=False`
- Composable: Can compose with other list operations

**Optimization (2-morphism):**
```python
from quiver.bicategorical import optimize

# If we have nested batches:
pipeline = fetch_bills >> Batch(transform) >> Batch(classify)

# Optimizer can fuse into single batch:
optimized = optimize(pipeline)
# Result: fetch_bills >> Batch(transform >> classify)

# This is a 2-morphism (semantic equivalence, different cost)
```

---

## Example 4: Entity Resolution with Embeddings

### Threadbare Use Case

Match "Alliance Defending Freedom" across data sources:
- SOPR: "Alliance Defending Freedom"
- FEC: "ADF"
- Open Secrets: "Alliance Defense Fund" (former name)

Solution: Embedding-based similarity search

### Proposed Quiver Code (Categorical)
```python
from quiver import DataType, execute
from quiver.connectors import OpenAI, PostgresDB

# Types
OrgName = DataType("OrgName", schema={"text": str})
Embedding = DataType("Embedding", schema={"vector": list[float]})
Match = DataType("Match", schema={"id": int, "name": str, "distance": float})

# Connectors
openai = OpenAI(api_key=...)
db = PostgresDB("postgresql://localhost/threadbare")

# Morphisms
embed = openai.embedding(
    dom=OrgName,
    cod=Embedding,
    model="text-embedding-3-small",
)

# pgvector similarity search
search_similar = db.query(
    sql="""
    SELECT id, name, embedding <=> $1 AS distance
    FROM organization_embeddings
    ORDER BY distance
    LIMIT 5
    """,
    dom=Embedding,
    cod=DataType("List[Match]"),
)

# Filter high-confidence matches
filter_threshold = Transform(
    name="filter_threshold",
    dom=DataType("List[Match]"),
    cod=DataType("List[Match]"),
    fn=lambda matches: [m for m in matches if m.distance < 0.2],
)

# Take best match
best_match = Transform(
    name="best_match",
    dom=DataType("List[Match]"),
    cod=Match,
    fn=lambda matches: matches[0] if matches else None,
)

# Full pipeline: OrgName → Match
resolve_entity = embed >> search_similar >> filter_threshold >> best_match

# Execute
query = OrgName(text="ADF")
match = execute(resolve_entity, query)
print(f"Matched to: {match.name} (distance: {match.distance})")
```

**LLM-Enhanced Version:**

```python
from quiver.morphisms import EntityLinker

# Use LLM to decide between candidates
llm_linker = EntityLinker(
    llm=openai.chat,
    prompt_template="""
    Which organization is "{query}" referring to?

    Candidates:
    {candidates}

    Return JSON: {{"match": "...", "confidence": 0.0-1.0, "reasoning": "..."}}
    """,
    confidence_threshold=0.8,
)

# Pipeline: OrgName → List[Match] → Match
resolve_with_llm = (
    embed >>
    search_similar >>
    llm_linker  # LLM decides between top candidates
)
```

**Categorical properties:**
- Pure transformations: `embed`, `filter_threshold`, `best_match` are pure
- Effectful operations: Database query, LLM call
- Composable: Each step is a morphism
- Type-safe: Embedding → List[Match] enforced at composition time

---

## Example 5: Incremental Sync with Change Detection

### Threadbare Use Case

Weekly sync of LegiScan datasets:
- Only process datasets that changed (hash comparison)
- Store state between runs
- Detect inserts, updates, deletes

### Proposed Quiver Code (Categorical)
```python
from quiver import DataType, execute
from quiver.morphisms import IncrementalSync
from quiver.connectors import RestAPI, PostgresDB

# Types
Query = DataType("Query", schema={"state": str})
Dataset = DataType("Dataset", schema={"id": str, "hash": str, "data": dict})
Change = DataType("Change", schema={"id": str, "action": str})

# Connectors
legiscan = RestAPI("https://api.legiscan.com")
db = PostgresDB("postgresql://localhost/threadbare")

# Fetch current datasets from LegiScan
fetch_datasets = legiscan.get(
    endpoint="/datasets",
    dom=Query,
    cod=DataType("List[Dataset]"),
)

# State store (stores hashes between runs)
class StateStore:
    def __init__(self, db):
        self.db = db

    def get_hashes(self):
        result = self.db.execute("SELECT id, hash FROM sync_state")
        return {row['id']: row['hash'] for row in result}

    def set_hashes(self, hashes):
        # Update database
        for id, hash in hashes.items():
            self.db.execute(
                "INSERT INTO sync_state (id, hash) VALUES ($1, $2) "
                "ON CONFLICT (id) DO UPDATE SET hash = $2",
                (id, hash)
            )

state_store = StateStore(db)

# Incremental sync morphism
detect_changes = IncrementalSync(
    source=fetch_datasets,
    key_fn=lambda dataset: dataset.id,
    hash_fn=lambda dataset: dataset.hash,
    state_store=state_store,
)

# Process changes
process_change = Transform(
    name="process_change",
    dom=Change,
    cod=DataType("ProcessedChange"),
    fn=lambda change: {
        "id": change.id,
        "action": change.action,
        "processed_at": datetime.now(),
    },
)

batch_process = Batch(
    inner=process_change,
    batch_size=50,
)

# Full pipeline: Query → List[ProcessedChange]
sync_pipeline = detect_changes >> batch_process

# Execute
changes = execute(sync_pipeline, Query(state="CA"))
print(f"Detected {len(changes)} changes")
```

**Categorical properties:**
- State threading: Uses state_store to track previous hashes
- Effectful: Database reads/writes for state
- Idempotent: Running twice with no changes produces empty list
- Composable: Detect → Process → Store as morphism chain

---

## Example 6: Optimization via 2-Morphisms

### Threadbare Use Case

Pipeline has redundancies:
- Two separate filters on bills
- Identity morphism inserted by mistake
- Two database queries that could be fused

### Proposed Quiver Code (Categorical)
```python
from quiver import DataType, execute
from quiver.morphisms import Transform, Filter
from quiver.bicategorical import optimize, TwoMorphism

# Types
Bill = DataType("Bill")
FilteredBill = DataType("FilteredBill")

# Original pipeline (inefficient)
fetch_bills: Query → List[Bill]

filter1 = Filter(
    name="filter1",
    dom=Bill,
    cod=Bill,
    fn=lambda bill: "transgender" in bill.title.lower(),
)

filter2 = Filter(
    name="filter2",
    dom=Bill,
    cod=Bill,
    fn=lambda bill: bill.year == 2024,
)

transform = Transform(
    name="transform",
    dom=Bill,
    cod=FilteredBill,
    fn=lambda bill: FilteredBill(id=bill.id, title=bill.title),
)

# Inefficient pipeline
pipeline = fetch_bills >> filter1 >> filter2 >> identity(Bill) >> transform

# Optimize
from quiver.bicategorical import Optimizer

optimizer = Optimizer(strategy="greedy")
optimized = optimizer.optimize(pipeline)

# Result: Fuses filters and eliminates identity
# optimized = fetch_bills >> fused_filter >> transform
# where fused_filter = λb. filter1(b) and filter2(b)

print(optimizer.explain(pipeline, optimized))
# Output:
# Optimization Summary:
#   Strategy: greedy
#   Rewrites applied: 2
#   Original cost: 0.503
#   Optimized cost: 0.252
#   Improvement: 0.251 (50%)
#
#   Rewrites:
#   1. filter_fusion: filter1 >> filter2 → fused_filter
#   2. identity_elimination: f >> id → f
```

**Manual 2-Morphism:**

```python
from quiver.bicategorical import TwoMorphism

# Create fused filter manually
fused_filter = Filter(
    name="fused_filter",
    dom=Bill,
    cod=Bill,
    fn=lambda bill: (
        "transgender" in bill.title.lower() and
        bill.year == 2024
    ),
)

# Create 2-morphism witnessing equivalence
filter_fusion = TwoMorphism(
    source=filter1 >> filter2,
    target=fused_filter,
    name="filter_fusion",
    preserve_semantics=True,  # Semantically equivalent
    improvement=0.001,  # Saves one function call
)

# Apply the rewrite
optimized_pipeline = filter_fusion.apply()
```

**Categorical properties:**
- 2-morphisms witness semantic equivalence
- Optimizations are transformations between morphisms
- Cost model guides optimization choices
- All rewrites preserve correctness (verified by `preserve_semantics=True`)

---

## Example 7: Full Threadbare Pipeline

### Complete End-to-End Example

Fetch bills from LegiScan, classify with GPT-4, store in Postgres + Neo4j.

```python
from quiver import DataType, execute, if_then_else, Batch
from quiver.connectors import RestAPI, OpenAI, PostgresDB, Neo4jConnection
from quiver.morphisms import Transform

# ============= Types =============
Query = DataType("Query")
Bill = DataType("Bill", schema={"id": str, "title": str, "text": str})
Classification = DataType("Classification", schema={"label": str, "confidence": float})
BillWithClass = DataType("BillWithClass", schema={"bill": Bill, "classification": Classification})
StoredBill = DataType("StoredBill", schema={"id": int})
GraphNode = DataType("GraphNode", schema={"id": int})

# ============= Connectors =============
legiscan = RestAPI("https://api.legiscan.com", api_key=...)
openai = OpenAI(api_key=...)
postgres = PostgresDB("postgresql://localhost/threadbare")
neo4j = Neo4jConnection("bolt://localhost:7687", auth=(...))

# ============= Fetch Bills =============
fetch_bills = legiscan.get(
    endpoint="/datasets/{session}/bills",
    dom=Query,
    cod=DataType("List[Bill]"),
)

# ============= Classification =============
classify_title = openai.chat(
    prompt="Is this bill anti-trans? {title}",
    dom=Bill,
    cod=Classification,
)

# Deep classification (for ambiguous bills)
fetch_pdf = legiscan.get(
    endpoint="/bills/{id}/text",
    dom=Bill,
    cod=DataType("PDF"),
)

parse_pdf = Transform(
    name="parse_pdf",
    dom=DataType("PDF"),
    cod=DataType("Text"),
    fn=lambda pdf: parse_pdf_bytes(pdf),
)

classify_full = openai.chat(
    prompt="Analyze full bill: {text}",
    dom=DataType("Text"),
    cod=Classification,
)

deep_classify = fetch_pdf >> parse_pdf >> classify_full

# Conditional classification
def classify_with_fallback(bill):
    classification = classify_title.execute(bill)

    if classification.label == "ambiguous":
        classification = deep_classify.execute(bill)

    return BillWithClass(bill=bill, classification=classification)

batch_classify = Batch(
    inner=Transform("classify_with_fallback", Bill, BillWithClass, fn=classify_with_fallback),
    batch_size=100,
    rate_limit=RateLimit(3, 1),  # 3 per second
)

# ============= Storage =============
store_postgres = postgres.query(
    sql="""
    INSERT INTO bills (legiscan_id, title, classification, confidence)
    VALUES ($1, $2, $3, $4)
    RETURNING id
    """,
    dom=BillWithClass,
    cod=StoredBill,
)

store_neo4j = neo4j.query(
    cypher="""
    CREATE (b:Bill {
        legiscan_id: $legiscan_id,
        title: $title,
        classification: $classification
    })
    RETURN b
    """,
    dom=BillWithClass,
    cod=GraphNode,
)

# Parallel storage (Postgres and Neo4j simultaneously)
from quiver.monoidal import parallel

store_both = parallel(store_postgres, store_neo4j)  # Uses @ operator
# Type: BillWithClass → (StoredBill, GraphNode)

batch_store = Batch(
    inner=store_both,
    batch_size=50,
)

# ============= Full Pipeline =============
threadbare_pipeline = (
    fetch_bills >>           # Query → List[Bill]
    batch_classify >>        # List[Bill] → List[BillWithClass]
    batch_store              # List[BillWithClass] → List[(StoredBill, GraphNode)]
)

# ============= Execute =============
query = Query(session_id="2024")
results = execute(threadbare_pipeline, query)

print(f"Processed {len(results)} bills")
print(f"Total cost: ${threadbare_pipeline.cost * len(results)}")
```

**Categorical properties:**
- **Type safety:** Each `>>` composition checks domain/codomain match
- **Effect tracking:** LLM calls and database operations marked as effectful
- **Parallel execution:** Postgres and Neo4j writes happen simultaneously via `@`
- **Batching:** Automatic chunking with rate limiting
- **Cost tracking:** Total cost computed from per-morphism costs
- **Optimization:** Can apply 2-morphisms to fuse operations

**Verification:**
```python
# Property-based test (Hypothesis)
from hypothesis import given, strategies as st

@given(st.lists(st.builds(Bill)))
def test_pipeline_preserves_count(bills):
    """Pipeline should process all bills."""
    results = execute(threadbare_pipeline, bills)
    assert len(results) == len(bills)

@given(st.builds(Bill))
def test_classification_purity(bill):
    """Classification should be deterministic for non-LLM parts."""
    # Skip LLM (non-deterministic), test only parsing
    pdf = fetch_pdf.execute(bill)
    text1 = parse_pdf.execute(pdf)
    text2 = parse_pdf.execute(pdf)
    assert text1 == text2, "PDF parsing should be deterministic"
```

---

## Summary: Categorical Benefits

### 1. Type Safety
- Catch errors at **composition time**, not runtime
- `f: A → B` and `g: C → D` can't compose if `B ≠ C`

### 2. Effect Tracking
- Pure morphisms: Can cache, reorder, parallelize
- Effectful morphisms: Must preserve ordering
- Explicit in type: `is_pure` flag

### 3. Optimization
- 2-morphisms witness semantic equivalences
- Optimizer automatically fuses operations
- Cost model guides choices

### 4. Composition
- Small, reusable morphisms
- Pipelines as first-class values
- Sequential: `>>`
- Parallel: `@`

### 5. Testability
- Property-based testing of categorical laws
- Hypothesis strategies for morphisms
- Verify: identity, associativity, purity

### 6. Refactorability
- Change implementation without changing interface
- 2-morphisms prove equivalence
- Optimizations don't break semantics

---

## Questions for fp-purist Agent

1. **Conditional API:** Is the helper function `conditional_with_context` sufficient, or should we implement full coproducts immediately?

2. **Effect Tracking:** Are there any edge cases where `is_pure` flag is insufficient? Should we track specific effect types (IO, State, Error)?

3. **Batch Functor:** Should we enforce functor laws strictly, or accept that Batch is an "approximate functor" (2-morphism)?

4. **Transaction Semantics:** For dual-database writes, should we implement proper 2-phase commit, or is "best effort + compensating transactions" acceptable?

5. **Cost Tracking:** Should `Morphism` base class have `get_actual_cost()` method for dynamic cost calculation (esp. LLMs)?

6. **Property Tests:** What additional categorical properties should we verify beyond identity, associativity, and purity?

---

## Next Steps

1. **Review:** fp-purist reviews these designs for categorical correctness
2. **Prototype:** Implement Neo4j connector as proof-of-concept
3. **Test:** Write property-based tests for new categorical laws
4. **Iterate:** Refine based on actual usage in Threadbare
5. **Document:** Add these examples to Quiver documentation

**Goal:** Ensure all Threadbare features are **categorically sound** before implementation.
