#!/usr/bin/env python3
"""
End-to-End Example: Using All 3 Essential Connectors

This example demonstrates a realistic data pipeline using:
1. PostgreSQL - Fetch user data from database
2. REST API - Enrich data from external API
3. OpenAI - Generate insights with LLM

The pipeline:
  User ID → [Postgres] → User → [REST API] → Enriched User → [OpenAI] → Summary

This showcases Quiver's core value proposition:
- Compose heterogeneous operations with >>
- Type safety across different data sources
- Clear, readable pipelines
"""

import os
from quiver import DataType, execute
from quiver.connectors import PostgresDB, RestAPI, OpenAIChat
from quiver.morphisms import Transform

print("=" * 70)
print("END-TO-END EXAMPLE: Database → API → LLM Pipeline")
print("=" * 70)

# =================================================================
# Step 1: Define Types
# =================================================================

print("\n" + "=" * 70)
print("STEP 1: Define Types")
print("=" * 70)

UserId = DataType("UserId", int)
User = DataType("User", dict)
EnrichedUser = DataType("EnrichedUser", dict)
Summary = DataType("Summary", str)

print("\nTypes defined:")
print(f"  - UserId: {UserId}")
print(f"  - User: {User}")
print(f"  - EnrichedUser: {EnrichedUser}")
print(f"  - Summary: {Summary}")

# =================================================================
# Step 2: Create Connectors
# =================================================================

print("\n" + "=" * 70)
print("STEP 2: Create Connectors")
print("=" * 70)

# For this example, we'll use mock implementations
# In production, you'd use real connection strings and API keys

# Mock PostgreSQL connector
# In production: db = PostgresDB("postgresql://user:pass@localhost/mydb")
print("\n[Mock] PostgreSQL Database Connector")
print("  In production: PostgresDB('postgresql://user:pass@localhost/mydb')")

from quiver.core.morphism import Morphism


class MockPostgresQuery(Morphism):
    """Mock PostgreSQL query for demonstration."""

    is_pure = False

    def __init__(self, query, dom, cod, name="fetch_user"):
        super().__init__(name, dom, cod)
        self.query = query

    def execute_impl(self, user_id):
        # Return mock user data
        if isinstance(user_id, dict):
            user_id = user_id.get("user_id", user_id.get("value", 1))
        return {
            "id": user_id,
            "name": "Alice Smith",
            "email": "alice@example.com",
            "role": "Data Engineer",
        }


class MockPostgresDB:
    """Mock PostgreSQL connector for demonstration."""

    def query_one(self, query, dom, cod, **kwargs):
        """Mock query_one that returns a morphism."""
        name = kwargs.get("name", "fetch_user")
        return MockPostgresQuery(query, dom, cod, name)


db = MockPostgresDB()

# Mock REST API connector
# In production: api = RestAPI("https://api.example.com", api_key=os.getenv("API_KEY"))
print("\n[Mock] REST API Connector")
print("  In production: RestAPI('https://api.example.com', api_key=...)")


class MockRestGet(Morphism):
    """Mock REST GET request for demonstration."""

    is_pure = False

    def __init__(self, endpoint, dom, cod, name="enrich_user"):
        super().__init__(name, dom, cod)
        self.endpoint = endpoint

    def execute_impl(self, user_data):
        # Enrich with additional data
        return {
            **user_data,
            "location": "San Francisco, CA",
            "skills": ["Python", "SQL", "Data Engineering"],
            "projects": 42,
            "years_experience": 5,
        }


class MockRestAPI:
    """Mock REST API connector for demonstration."""

    def get(self, endpoint, dom, cod, **kwargs):
        """Mock GET request that returns a morphism."""
        name = kwargs.get("name", "enrich_user")
        return MockRestGet(endpoint, dom, cod, name)


api = MockRestAPI()

# Mock OpenAI connector
# In production: ai = OpenAIChat(...)
print("\n[Mock] OpenAI Chat Connector")
print("  In production: OpenAIChat(api_key=os.getenv('OPENAI_API_KEY'), ...)")


class MockOpenAIChat(Morphism):
    """Mock OpenAI chat connector for demonstration."""

    is_pure = False

    def __init__(self, name="summarize", **kwargs):
        super().__init__(name, EnrichedUser, Summary)

    def execute_impl(self, user_data):
        # Generate mock summary
        name = user_data.get("name", "Unknown")
        role = user_data.get("role", "Unknown")
        location = user_data.get("location", "Unknown")
        skills = user_data.get("skills", [])
        experience = user_data.get("years_experience", 0)

        return f"""🌟 Profile Summary: {name}

{name} is a skilled {role} based in {location} with {experience} years of
professional experience. They specialize in {', '.join(skills[:3])}, and have
contributed to {user_data.get('projects', 0)} projects throughout their career.

Key Strengths:
• Expertise in {skills[0] if skills else 'various technologies'}
• Strong background in data engineering and analytics
• Proven track record with multiple successful projects

This profile demonstrates a well-rounded professional with both technical
skills and practical experience."""


ai = MockOpenAIChat()

# =================================================================
# Step 3: Create Individual Morphisms
# =================================================================

print("\n" + "=" * 70)
print("STEP 3: Create Individual Morphisms")
print("=" * 70)

# Morphism 1: Fetch user from database
fetch_user = db.query_one(
    "SELECT * FROM users WHERE id = %(user_id)s", dom=UserId, cod=User, name="fetch_user"
)

print(f"\n1. Database Query: {fetch_user.name}")
print(f"   Type: {fetch_user.dom} → {fetch_user.cod}")
print(f"   Purpose: Fetch user data from PostgreSQL")

# Morphism 2: Enrich user data from API
enrich_user = api.get(
    "/users/{id}/enrich", dom=User, cod=EnrichedUser, name="enrich_user"
)

print(f"\n2. API Call: {enrich_user.name}")
print(f"   Type: {enrich_user.dom} → {enrich_user.cod}")
print(f"   Purpose: Enrich user data with additional information")

# Morphism 3: Generate summary with LLM
summarize = ai

print(f"\n3. LLM Generation: {summarize.name}")
print(f"   Type: {summarize.dom} → {summarize.cod}")
print(f"   Purpose: Generate human-readable profile summary")

# =================================================================
# Step 4: Compose the Pipeline
# =================================================================

print("\n" + "=" * 70)
print("STEP 4: Compose the Pipeline")
print("=" * 70)

# This is the magic of Quiver: compose heterogeneous operations with >>
pipeline = fetch_user >> enrich_user >> summarize

print("\nComposed Pipeline:")
print(f"  {pipeline}")
print("\nData Flow:")
print("  User ID (int)")
print("    ↓ [PostgreSQL Query]")
print("  User (dict)")
print("    ↓ [REST API Call]")
print("  Enriched User (dict)")
print("    ↓ [OpenAI LLM]")
print("  Summary (str)")

# =================================================================
# Step 5: Execute the Pipeline
# =================================================================

print("\n" + "=" * 70)
print("STEP 5: Execute the Pipeline")
print("=" * 70)

# Execute with a user ID
user_id = 123

print(f"\nInput: User ID = {user_id}")
print("\nExecuting pipeline...")
print("-" * 70)

result = execute(pipeline, {"user_id": user_id})

print("\nOutput:")
print(result)

# =================================================================
# Step 6: Show Composability
# =================================================================

print("\n" + "=" * 70)
print("STEP 6: Composability - Add More Morphisms")
print("=" * 70)

# We can easily add more steps to the pipeline
# For example, let's add a transform to extract key facts


class ExtractKeyFacts(Transform):
    """Extract key facts from the summary."""

    def __init__(self):
        super().__init__(name="extract_facts", dom=Summary, cod=DataType("Facts", list))

    def execute_impl(self, summary):
        # Simple extraction (in reality, could use NLP)
        facts = []
        for line in summary.split("\n"):
            line = line.strip()
            if line.startswith("•"):
                facts.append(line[1:].strip())
        return facts


extract_facts = ExtractKeyFacts()

# Extend the pipeline
extended_pipeline = fetch_user >> enrich_user >> summarize >> extract_facts

print("\nExtended Pipeline:")
print(f"  {extended_pipeline}")
print("\nData Flow (Extended):")
print("  User ID → User → Enriched User → Summary → Key Facts")

# Execute extended pipeline
print("\nExecuting extended pipeline...")
facts = execute(extended_pipeline, {"user_id": user_id})

print("\nExtracted Key Facts:")
for i, fact in enumerate(facts, 1):
    print(f"  {i}. {fact}")

# =================================================================
# Step 7: Real-World Usage Pattern
# =================================================================

print("\n" + "=" * 70)
print("STEP 7: Real-World Usage Pattern")
print("=" * 70)

print("""
In production, you would:

1. Setup Connectors Once:
   ```python
   # Database
   db = PostgresDB(os.getenv("DATABASE_URL"))

   # API
   api = RestAPI(
       "https://api.example.com",
       api_key=os.getenv("API_KEY")
   )

   # LLM
   ai = OpenAIChat(
       api_key=os.getenv("OPENAI_API_KEY"),
       model="gpt-4",
       system_prompt="You are a helpful assistant..."
   )
   ```

2. Define Reusable Morphisms:
   ```python
   fetch_user = db.query_one(
       "SELECT * FROM users WHERE id = %(id)s",
       dom=UserId,
       cod=User
   )

   enrich_user = api.get(
       "/users/{id}/enrich",
       dom=User,
       cod=EnrichedUser
   )

   summarize = ai.chat(
       "Summarize this user profile: {user}",
       dom=EnrichedUser,
       cod=Summary
   )
   ```

3. Compose and Execute:
   ```python
   pipeline = fetch_user >> enrich_user >> summarize
   result = execute(pipeline, user_id)
   ```

4. Benefits:
   ✓ Type-safe composition
   ✓ Clear data flow
   ✓ Reusable components
   ✓ Easy to test
   ✓ Easy to modify (add/remove steps)
   ✓ Works across heterogeneous data sources
""")

# =================================================================
# Summary
# =================================================================

print("=" * 70)
print("SUMMARY: What We Demonstrated")
print("=" * 70)

print("""
✅ Connected to 3 different data sources:
   • PostgreSQL database
   • REST API
   • OpenAI LLM

✅ Composed them with the >> operator:
   • Type-safe composition
   • Clear, linear data flow
   • Easy to understand

✅ Extended the pipeline easily:
   • Added new transformation step
   • No changes to existing code
   • Compositional by design

✅ Showed real-world patterns:
   • Setup connectors once
   • Define reusable morphisms
   • Compose and execute

This is the core value of Quiver:
🎯 Unify all data operations under one simple abstraction
🎯 Compose them safely with mathematical guarantees
🎯 Write clear, maintainable data pipelines
""")

print("=" * 70)
print("Next Steps:")
print("  - Run this example: python examples/05_connectors_end_to_end.py")
print("  - Try with real connectors using your credentials")
print("  - Build your own custom pipelines")
print("  - Explore query optimization (Layer 6)")
print("=" * 70)
