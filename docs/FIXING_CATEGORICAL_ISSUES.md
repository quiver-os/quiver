# Game Plan: Fixing Categorical Issues

This document outlines a concrete plan to address the issues identified in the categorical review.

## Summary of Findings

The category-theory-rigorist identified that Quiver implements a **pragmatic approximation** of category theory with several critical gaps. The base structure is sound, but execution semantics and advanced structures need work.

### What's Working ✓
- ✅ Base categorical laws (associativity, identity)
- ✅ Type system (domain/codomain checking)
- ✅ DisCoPy foundation
- ✅ Purity for basic morphisms
- ✅ Composition-time type safety

### Critical Issues 🔴
1. **Broken parallel execution** - `(f @ g)(x, y)` produces wrong results
2. **Impure traced morphisms** - Mutable state violates categorical purity
3. **Missing coherence verification** - No tests for monoidal/bicategorical laws
4. **Execution escape hatch** - `execute_impl` allows non-categorical code
5. **2-morphisms aren't real 2-morphisms** - No interchange law

---

## Phase 1: Critical Fixes (Required for Soundness)

### 1.1 Fix Parallel Execution [PRIORITY 1]

**Issue:** `ParallelExecutor._extract_parallel_morphisms` is broken
- Current: `(f @ g)(5, 7)` → `(5, 7, 5, 7, ...)` ❌
- Expected: `(f @ g)(5, 7)` → `(f(5), g(7))` ✓

**Files to fix:**
- `src/quiver/monoidal/parallel.py:42-62`

**Action plan:**
1. Properly parse DisCoPy diagram to extract parallel morphisms
2. Apply each morphism to its corresponding input component
3. Combine results into tensor product
4. Enable `test_parallel_execution_correctness` in test suite

**Test coverage:**
```python
# Should pass after fix:
@given(small_ints, small_ints, tiny_ints, tiny_ints)
def test_parallel_execution_correctness(x, y, a, b):
    f = AddN("f", Int, Int, n=a)
    g = MultiplyN("g", Int, Int, n=b)

    result = execute(f @ g, (x, y))
    expected = (x + a, y * b)

    assert result == expected  # ✓
```

**Estimated effort:** 4-6 hours

---

### 1.2 Make Traced Morphisms Pure [PRIORITY 2]

**Issue:** `TracedMorphism.execute_impl` mutates `self.state`
- Current: `self.state = new_state` violates purity
- Problem: Morphisms should be immutable functions

**Files to fix:**
- `src/quiver/traced/morphism.py:66-77`

**Design options:**

**Option A: Immutable Traced Morphisms** (Preferred)
```python
class TracedMorphism:
    def execute_impl(self, x):
        # Return (output, new_traced_morphism)
        y, new_state = self.inner.execute((x, self.state))
        new_morphism = TracedMorphism(
            name=self.name,
            inner=self.inner,
            state=new_state  # New state
        )
        return (y, new_morphism)
```

Pros: Categorically pure
Cons: API change, users must handle new morphism

**Option B: Explicit Effect Tracking** (Alternative)
```python
class TracedMorphism(EffectfulMorphism):  # New base class
    is_pure = False  # Explicitly not pure

    # Document that this violates categorical purity
    # but is pragmatic for stateful iteration
```

Pros: Honest about limitations, simpler API
Cons: Gives up on categorical purity

**Recommendation:** Start with Option B (document limitations), migrate to Option A in v0.2.0

**Test coverage:**
```python
# Enable after fix:
def test_traced_morphism_purity():
    loop = repeat_until(...)

    # Execute multiple times
    result1 = execute(loop, initial_state)
    result2 = execute(loop, initial_state)

    # Should be deterministic
    assert result1 == result2
```

**Estimated effort:** 6-8 hours (Option A), 2 hours (Option B)

---

### 1.3 Add Monoidal Coherence Tests [PRIORITY 3]

**Issue:** No verification of pentagon/triangle identities

**Action plan:**
1. Implement monoidal unit `I` such that `I @ A ≅ A`
2. Add tests for pentagon coherence
3. Add tests for triangle coherence
4. Enable skipped tests in `test_categorical_laws.py`

**Files to create/modify:**
- `src/quiver/monoidal/unit.py` (new)
- `tests/unit/test_categorical_laws.py` (enable skipped tests)

**Test coverage:**
```python
def test_monoidal_unit_left():
    """Test I @ A ≅ A"""
    I = monoidal_unit()
    A = Ty("A")

    result_type = I @ A
    assert result_type ≅ A  # Isomorphism

def test_pentagon_coherence():
    """Test pentagon identity for associativity"""
    # Verify all paths in pentagon diagram commute
```

**Estimated effort:** 4-6 hours

---

## Phase 2: Documentation & Honesty (Required for Credibility)

### 2.1 Update VISION.md to Be Honest About Gaps

**Issue:** VISION.md claims "formal guarantees" we don't fully deliver

**Action plan:**
1. Add "Current Limitations" section
2. Document the execution escape hatch
3. Clarify what "type safety" means (composition-time, not runtime)
4. Acknowledge pragmatic approximations

**Example addition:**
```markdown
## Current Limitations

Quiver aims for full categorical rigor but currently makes pragmatic compromises:

### Execution Escape Hatch
The `execute_impl` method allows arbitrary Python code, which can:
- Have side effects
- Be non-deterministic
- Violate categorical laws

**Guideline:** Keep `execute_impl` pure (no side effects, deterministic)

### Traced Morphisms (v0.1.0)
Current implementation uses mutable state for pragmatic iteration.
This violates categorical purity but provides ergonomic API.

**Roadmap:** Pure traced morphisms in v0.2.0

### Type Safety
Quiver enforces type matching at **composition time** (A → B, B → C).
Runtime type checking relies on Python's type system.
```

**Estimated effort:** 1-2 hours

---

### 2.2 Add Categorical Correctness Guidelines

**Create:** `docs/CATEGORICAL_CORRECTNESS.md`

**Content:**
- How to write categorically correct morphisms
- Purity guidelines (no side effects)
- Type safety best practices
- Common pitfalls and how to avoid them

**Estimated effort:** 2-3 hours

---

## Phase 3: Strengthen Bicategorical Structure (Optional for v0.1.x)

### 3.1 Implement Proper 2-Morphisms

**Issue:** Current `TwoMorphism` is optimization rules, not 2-cells

**Long-term goal:** True bicategorical structure with:
- Vertical composition: `α • β` (compose 2-morphisms sequentially)
- Horizontal composition: `α * β` (compose 2-morphisms in parallel)
- Interchange law: `(α * β) • (γ * δ) = (α • γ) * (β • δ)`

**Recommendation:** Defer to v0.2.0+ unless critical

**Estimated effort:** 20+ hours

---

### 3.2 Prove Rewrite Rules Preserve Semantics

**Issue:** Optimization rules lack categorical justification

**Action plan:**
1. For each rewrite rule, prove it's a valid 2-morphism
2. Add formal proofs in comments or separate doc
3. Consider exporting to proof assistant (Coq/Lean)

**Recommendation:** Defer to v0.2.0+

**Estimated effort:** 10-15 hours per rule

---

## Phase 4: Long-Term Vision (v0.2.0+)

### 4.1 Implement Missing Categorical Constructions

**To add:**
- Limits and colimits (products, pullbacks)
- Adjunctions
- Kan extensions
- Enriched categories for resource tracking

### 4.2 Formal Verification

**Options:**
- Port core to Coq/Agda/Lean
- Generate proofs of categorical laws
- Extract verified code

### 4.3 Effect System

**Goal:** Separate pure and effectful morphisms at type level
- `Morphism[A, B]` - pure
- `EffectfulMorphism[A, B, E]` - with effect E
- Monad transformers for composition

---

## Priority Order for v0.1.1

**Must fix (blocks credibility):**
1. ✅ Add categorical law tests (DONE)
2. 🔴 Fix parallel execution (4-6 hours)
3. 🟡 Document traced morphism limitations (2 hours)
4. 🟡 Update VISION.md with honest limitations (1-2 hours)

**Should fix (improves soundness):**
5. 🟡 Make traced morphisms pure (6-8 hours) OR mark as effectful (2 hours)
6. 🟡 Add monoidal coherence tests (4-6 hours)
7. 🟡 Write categorical correctness guide (2-3 hours)

**Can defer (v0.2.0):**
8. ⚪ Proper bicategorical structure (20+ hours)
9. ⚪ Rewrite rule proofs (10-15 hours each)
10. ⚪ Formal verification (50+ hours)

---

## Success Metrics

After Phase 1 & 2, we should have:
- ✅ All categorical law tests passing (no skipped tests)
- ✅ Honest documentation about limitations
- ✅ Clear path forward documented
- ✅ Parallel execution working correctly
- ✅ Traced morphisms either pure or explicitly marked effectful

This establishes Quiver as a **pragmatic categorical framework** that:
1. Has sound mathematical foundations
2. Makes explicit, documented compromises
3. Provides a clear path to full rigor
4. Delivers practical value today

---

## Questions for Discussion

1. **Traced morphisms:** Pure (Option A) or effectful (Option B)?
2. **Timeline:** Ship fixes in v0.1.1 or wait for v0.2.0?
3. **Bicategorical structure:** Required or optional?
4. **Formal verification:** Worth the investment?

---

*This document reflects the findings from the category-theory-rigorist review (January 2025).*
