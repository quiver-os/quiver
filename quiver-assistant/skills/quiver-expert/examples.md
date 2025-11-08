# Quiver Pipeline Examples

Real-world examples of Quiver pipelines for common use cases.

## Table of Contents

1. [ETL Pipelines](#etl-pipelines)
2. [LLM-Powered Processing](#llm-powered-processing)
3. [API Integration](#api-integration)
4. [Conversational Agents](#conversational-agents)
5. [Data Analysis](#data-analysis)
6. [Multi-Agent Systems](#multi-agent-systems)

---

## ETL Pipelines

### Example 1: CSV Processing

Clean, transform, and export CSV data:

```python
from quiver.morphisms import ReadFile, WriteFile, Transform
from quiver.core.types import DataType
from quiver.effects import Effect
import pandas as pd

# Types
DataFrameType = DataType("DataFrame", pd.DataFrame)

# Read CSV
read_csv = ReadFile("raw_data.csv", format="csv")

# Clean data
def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """Remove nulls, fix types, normalize columns."""
    df = df.dropna()
    df['date'] = pd.to_datetime(df['date'])
    df['amount'] = df['amount'].astype(float)
    df.columns = [c.lower().strip() for c in df.columns]
    return df

clean = Transform("clean", DataFrameType, DataFrameType, clean_data, effects=Effect.PURE)

# Enrich data
def enrich_data(df: pd.DataFrame) -> pd.DataFrame:
    """Add computed columns."""
    df['year'] = df['date'].dt.year
    df['month'] = df['date'].dt.month
    df['category'] = df['amount'].apply(lambda x: 'high' if x > 1000 else 'low')
    return df

enrich = Transform("enrich", DataFrameType, DataFrameType, enrich_data, effects=Effect.PURE)

# Write output
write_csv = WriteFile("clean_data.csv", format="csv")

# Compose pipeline
etl_pipeline = read_csv >> clean >> enrich >> write_csv

# Execute
etl_pipeline.execute(None)
print("ETL complete!")
```

### Example 2: Database Migration

Read from one database, transform, write to another:

```python
from quiver.connectors import DatabaseRead, DatabaseWrite
from quiver.morphisms import Transform
from quiver.effects import Effect

# Source database
source_config = {
    "type": "postgresql",
    "host": "old-db.example.com",
    "database": "legacy_db",
    "query": "SELECT * FROM customers"
}
read_source = DatabaseRead("read_legacy", source_config)

# Transform schema
def transform_schema(rows: list[dict]) -> list[dict]:
    """Convert legacy schema to new schema."""
    return [
        {
            "customer_id": row["id"],
            "full_name": f"{row['first_name']} {row['last_name']}",
            "email": row["email"].lower(),
            "created_at": row["signup_date"]
        }
        for row in rows
    ]

transform = Transform(
    "transform_schema",
    DataType("Records", list[dict]),
    DataType("Records", list[dict]),
    transform_schema,
    effects=Effect.PURE
)

# Target database
target_config = {
    "type": "postgresql",
    "host": "new-db.example.com",
    "database": "production_db",
    "table": "customers"
}
write_target = DatabaseWrite("write_new", target_config)

# Compose
migration_pipeline = read_source >> transform >> write_target

# Execute
migration_pipeline.execute(None)
```

---

## LLM-Powered Processing

### Example 1: Batch Sentiment Analysis

Classify sentiment of customer reviews:

```python
from quiver.connectors import OpenAIChat
from quiver.morphisms import Transform, Map, CachedMorphism
from quiver.cache import InMemoryCache
from quiver.core.types import DataType
import os

# Types
StrType = DataType("Str", str)

# Create deterministic LLM for caching
llm = OpenAIChat(
    api_key=os.getenv("OPENAI_API_KEY"),
    model="gpt-4",
    temperature=0.0  # Deterministic!
)

# Create prompt
def sentiment_prompt(review: str) -> str:
    return f"""Classify the sentiment of this review as exactly one of: positive, negative, neutral

Review: {review}

Sentiment:"""

prompt = Transform("sentiment_prompt", StrType, StrType, sentiment_prompt)

# Compose classifier
classifier = prompt >> llm

# Add caching (saves cost on duplicate reviews)
cache = InMemoryCache(max_size=10000)
cached_classifier = CachedMorphism(classifier, cache, ttl=86400)  # 24 hours

# Map over reviews
batch_classifier = Map(cached_classifier)

# Execute
reviews = [
    "This product is amazing! Best purchase ever.",
    "Terrible quality. Do not buy.",
    "It's okay. Nothing special.",
    "Absolutely love it!",
    "Waste of money."
]

sentiments = batch_classifier.execute(reviews)
for review, sentiment in zip(reviews, sentiments):
    print(f"{review[:30]}... → {sentiment.strip()}")

# Check cost
total_cost = batch_classifier.estimate_cost(reviews)
print(f"\nEstimated cost: ${total_cost.lower_bound():.4f} - ${total_cost.upper_bound():.4f}")
```

### Example 2: Document Summarization Pipeline

Multi-step AI pipeline: extract → summarize → action items:

```python
from quiver.connectors import OpenAIChat
from quiver.morphisms import Transform
from quiver.core.types import DataType
import os

StrType = DataType("Str", str)

# Step 1: Extract key points
extract_llm = OpenAIChat(
    api_key=os.getenv("OPENAI_API_KEY"),
    model="gpt-4",
    temperature=0.0
)

extract_prompt = Transform(
    "extract_prompt",
    StrType,
    StrType,
    lambda doc: f"""Extract the key points from this document as a bulleted list:

{doc}

Key points:"""
)

extract_step = extract_prompt >> extract_llm

# Step 2: Summarize key points
summarize_llm = OpenAIChat(
    api_key=os.getenv("OPENAI_API_KEY"),
    model="gpt-4",
    temperature=0.0
)

summarize_prompt = Transform(
    "summarize_prompt",
    StrType,
    StrType,
    lambda points: f"""Write a concise 2-3 sentence summary of these key points:

{points}

Summary:"""
)

summarize_step = summarize_prompt >> summarize_llm

# Step 3: Generate action items
action_llm = OpenAIChat(
    api_key=os.getenv("OPENAI_API_KEY"),
    model="gpt-4",
    temperature=0.3  # Slightly creative for action items
)

action_prompt = Transform(
    "action_prompt",
    StrType,
    StrType,
    lambda summary: f"""Based on this summary, generate 3-5 concrete action items:

{summary}

Action items:"""
)

action_step = action_prompt >> action_llm

# Compose full pipeline
doc_pipeline = extract_step >> summarize_step >> action_step

# Execute
document = """
Meeting Notes - Q4 Planning Session

The team discussed Q4 goals and priorities. We need to increase customer
retention by 15% and reduce churn. The product team will focus on improving
onboarding experience. Engineering will prioritize performance optimizations.
Marketing will launch a referral program. We agreed to meet weekly to track
progress and adjust plans as needed.

Budget constraints mean we need to prioritize high-impact initiatives. The
executive team approved hiring 2 additional engineers but postponed the office
expansion. Remote work will continue through Q4.
"""

result = doc_pipeline.execute(document)
print("Action Items:")
print(result)

# Estimate total cost
cost = doc_pipeline.estimate_cost(document)
print(f"\nTotal cost: ${cost.lower_bound():.4f} - ${cost.upper_bound():.4f}")
```

### Example 3: Data Enrichment with LLM

Enrich product data with LLM-generated descriptions:

```python
from quiver.morphisms import Transform, Map, ParallelMap
from quiver.connectors import OpenAIChat
from quiver.core.types import DataType
import os

# Types
ProductType = DataType("Product", dict)
StrType = DataType("Str", str)

# Create LLM
llm = OpenAIChat(
    api_key=os.getenv("OPENAI_API_KEY"),
    model="gpt-4",
    temperature=0.7  # Creative descriptions
)

# Extract product name
extract_name = Transform(
    "extract_name",
    ProductType,
    StrType,
    lambda p: p["name"]
)

# Generate prompt
def description_prompt(name: str) -> str:
    return f"""Write a compelling 2-sentence product description for: {name}

Description:"""

prompt = Transform("prompt", StrType, StrType, description_prompt)

# Combine into morphism
generate_description = extract_name >> prompt >> llm

# Add description to product
def add_description(product: dict, description: str) -> dict:
    return {**product, "description": description.strip()}

# Note: This requires a morphism that takes both product and generated description
# For simplicity, we'll use Map and process sequentially

# Create enricher
def enrich_product(product: dict) -> dict:
    description = generate_description.execute(product)
    return {**product, "description": description.strip()}

enricher = Transform("enrich", ProductType, ProductType, enrich_product)

# Parallel processing for multiple products
parallel_enricher = ParallelMap(enricher, max_workers=5)

# Execute
products = [
    {"id": 1, "name": "Wireless Headphones", "price": 99.99},
    {"id": 2, "name": "Smart Watch", "price": 249.99},
    {"id": 3, "name": "Laptop Stand", "price": 39.99}
]

enriched_products = parallel_enricher.execute(products)

for product in enriched_products:
    print(f"\n{product['name']} (${product['price']})")
    print(f"  {product['description']}")
```

---

## API Integration

### Example 1: Parallel API Fetching

Fetch user data from API in parallel:

```python
from quiver.connectors import APICall
from quiver.morphisms import ParallelMap
from quiver.core.types import DataType

# Types
UserIdType = DataType("UserId", int)
UserType = DataType("User", dict)

# Define API endpoint
get_user = APICall(
    name="get_user",
    url="https://jsonplaceholder.typicode.com/users/{id}",
    method="GET",
    source=UserIdType,
    target=UserType
)

# Create parallel fetcher
parallel_fetch = ParallelMap(get_user, max_workers=10)

# Execute
user_ids = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
users = parallel_fetch.execute(user_ids)

for user in users:
    print(f"User {user['id']}: {user['name']} ({user['email']})")
```

### Example 2: API Chain

Fetch user → fetch posts → enrich with comments:

```python
from quiver.connectors import APICall
from quiver.morphisms import Transform, Map
from quiver.core.types import DataType

# Types
UserIdType = DataType("UserId", int)
UserType = DataType("User", dict)
PostsType = DataType("Posts", list[dict])

# Step 1: Fetch user
get_user = APICall(
    name="get_user",
    url="https://jsonplaceholder.typicode.com/users/{user_id}",
    method="GET"
)

# Step 2: Extract user ID for posts
extract_id = Transform(
    "extract_id",
    UserType,
    UserIdType,
    lambda user: user["id"]
)

# Step 3: Fetch user's posts
get_posts = APICall(
    name="get_posts",
    url="https://jsonplaceholder.typicode.com/users/{user_id}/posts",
    method="GET"
)

# Compose pipeline
user_posts_pipeline = get_user >> extract_id >> get_posts

# Execute
posts = user_posts_pipeline.execute({"user_id": 1})
print(f"Found {len(posts)} posts")
for post in posts[:3]:
    print(f"  - {post['title']}")
```

---

## Conversational Agents

### Example 1: Coding Assistant

Agent with conversation memory to help with code:

```python
from quiver.connectors import OpenAIChat
from quiver.traced import create_conversational_agent, CompactionStrategy
import os

# Create LLM
llm = OpenAIChat(
    api_key=os.getenv("OPENAI_API_KEY"),
    model="gpt-4",
    temperature=0.7
)

# Create agent with memory
coding_assistant = create_conversational_agent(
    llm,
    name="coding_assistant",
    system_prompt="""You are an expert Python programmer.
Help users write clean, efficient code.
Provide examples and explain concepts clearly.""",
    max_history=20,
    compaction_strategy=CompactionStrategy.TRUNCATE_MIDDLE
)

# Multi-turn conversation
print("User: How do I read a CSV file in Python?")
response1 = coding_assistant.execute("How do I read a CSV file in Python?")
print(f"Assistant: {response1}\n")

print("User: What if the file is very large?")
response2 = coding_assistant.execute("What if the file is very large?")
print(f"Assistant: {response2}\n")

print("User: Show me an example with pandas")
response3 = coding_assistant.execute("Show me an example with pandas")
print(f"Assistant: {response3}\n")

# Check conversation history
history = coding_assistant.get_history()
print(f"\nConversation has {len(history)} messages")
print("\nHistory summary:")
print(coding_assistant.get_history_summary())
```

### Example 2: Research Assistant with Summarization

Agent that summarizes old messages to preserve context:

```python
from quiver.connectors import OpenAIChat
from quiver.traced import (
    ConversationalAgent,
    CompactionStrategy,
    Message
)
import os

# Main LLM for research
research_llm = OpenAIChat(
    api_key=os.getenv("OPENAI_API_KEY"),
    model="gpt-4",
    temperature=0.7
)

# Summarizer LLM (deterministic for consistency)
summarizer_llm = OpenAIChat(
    api_key=os.getenv("OPENAI_API_KEY"),
    model="gpt-4",
    temperature=0.0
)

# Summarizer function
def summarize_conversation(messages: list[Message]) -> str:
    """Summarize old messages."""
    text = "\n".join([f"{m.role.value}: {m.content}" for m in messages])
    prompt = f"""Briefly summarize this conversation, capturing the key topics and conclusions:

{text}

Summary:"""
    return summarizer_llm.execute(prompt)

# Create research agent
research_assistant = ConversationalAgent(
    name="research_assistant",
    llm=research_llm,
    system_prompt="""You are a research assistant.
Help synthesize information from multiple sources.
Remember previous papers and topics discussed.""",
    max_history=30,
    compaction_strategy=CompactionStrategy.SUMMARIZE_OLDEST,
    summarizer=summarize_conversation
)

# Long research conversation
research_assistant.execute("What does the transformer paper say about attention?")
research_assistant.execute("How does BERT differ from GPT?")
research_assistant.execute("Explain positional encodings")
# ... many more questions ...

# Old messages get summarized, not lost!
print(research_assistant.get_history_summary())
```

### Example 3: Functional Conversation Branching

Use immutable agents to branch conversations:

```python
from quiver.connectors import OpenAIChat
from quiver.traced import create_conversational_agent
import os

# Create LLM
llm = OpenAIChat(
    api_key=os.getenv("OPENAI_API_KEY"),
    model="gpt-4",
    temperature=0.7
)

# Create agent
agent = create_conversational_agent(
    llm,
    system_prompt="You are a helpful assistant"
)

# Start conversation
response1, agent1 = agent.chat_stateful("Tell me about cats")
print(f"Response: {response1}\n")

# Branch 1: Continue about cats
response2a, agent2a = agent1.chat_stateful("What breeds are popular?")
print(f"Branch A: {response2a}\n")

# Branch 2: Switch to dogs (from same starting point)
response2b, agent2b = agent1.chat_stateful("Actually, tell me about dogs")
print(f"Branch B: {response2b}\n")

# agent2a and agent2b have different histories!
print(f"Branch A history length: {len(agent2a.get_history())}")
print(f"Branch B history length: {len(agent2b.get_history())}")
```

---

## Data Analysis

### Example 1: Pandas Pipeline

Build analysis pipeline with pandas:

```python
from quiver.morphisms import Transform, ReadFile
from quiver.core.types import DataType
from quiver.effects import Effect
import pandas as pd

# Types
DataFrameType = DataType("DataFrame", pd.DataFrame)
StrType = DataType("Str", str)

# Read data
read_csv = ReadFile("sales_data.csv", format="csv")

# Aggregate by category
def aggregate_sales(df: pd.DataFrame) -> pd.DataFrame:
    return df.groupby('category').agg({
        'amount': ['sum', 'mean', 'count'],
        'customer_id': 'nunique'
    }).reset_index()

aggregate = Transform("aggregate", DataFrameType, DataFrameType, aggregate_sales)

# Format as report
def format_report(df: pd.DataFrame) -> str:
    report = "Sales Report\n" + "="*50 + "\n\n"
    for _, row in df.iterrows():
        report += f"Category: {row['category']}\n"
        report += f"  Total Sales: ${row[('amount', 'sum')]:,.2f}\n"
        report += f"  Avg Sale: ${row[('amount', 'mean')]:,.2f}\n"
        report += f"  Num Orders: {row[('amount', 'count')]}\n"
        report += f"  Unique Customers: {row[('customer_id', 'nunique')]}\n\n"
    return report

format_output = Transform("format", DataFrameType, StrType, format_report)

# Compose pipeline
analysis_pipeline = read_csv >> aggregate >> format_output

# Execute
report = analysis_pipeline.execute(None)
print(report)
```

### Example 2: Statistical Analysis with Caching

Expensive statistical computations with caching:

```python
from quiver.morphisms import Transform, CachedMorphism
from quiver.cache import InMemoryCache
from quiver.core.types import DataType
from quiver.effects import Effect
import pandas as pd
import numpy as np

DataFrameType = DataType("DataFrame", pd.DataFrame)
StatsType = DataType("Stats", dict)

# Expensive statistical analysis
def compute_stats(df: pd.DataFrame) -> dict:
    """Compute comprehensive statistics."""
    return {
        'mean': df['value'].mean(),
        'median': df['value'].median(),
        'std': df['value'].std(),
        'percentiles': {
            'p25': df['value'].quantile(0.25),
            'p50': df['value'].quantile(0.50),
            'p75': df['value'].quantile(0.75),
            'p95': df['value'].quantile(0.95),
            'p99': df['value'].quantile(0.99)
        },
        'distribution': {
            'skew': df['value'].skew(),
            'kurtosis': df['value'].kurtosis()
        }
    }

stats = Transform("compute_stats", DataFrameType, StatsType, compute_stats, effects=Effect.PURE)

# Cache it (expensive computation)
cache = InMemoryCache()
cached_stats = CachedMorphism(stats, cache, ttl=3600)

# Execute
df = pd.DataFrame({'value': np.random.normal(100, 15, 1000)})

result1 = cached_stats.execute(df)  # Computed
result2 = cached_stats.execute(df)  # From cache (instant!)

print(f"Mean: {result1['mean']:.2f}")
print(f"Median: {result1['median']:.2f}")
print(f"Std Dev: {result1['std']:.2f}")
print(f"\nPercentiles: {result1['percentiles']}")
```

---

## Multi-Agent Systems

### Example 1: Planner + Executor + Reviewer

Three agents collaborate on a task:

```python
from quiver.connectors import OpenAIChat
from quiver.traced import create_conversational_agent
import os

# Create LLMs
llm = OpenAIChat(
    api_key=os.getenv("OPENAI_API_KEY"),
    model="gpt-4",
    temperature=0.7
)

# Create specialized agents
planner = create_conversational_agent(
    llm,
    name="planner",
    system_prompt="You plan tasks and break them into steps"
)

executor = create_conversational_agent(
    llm,
    name="executor",
    system_prompt="You execute plans and write code"
)

reviewer = create_conversational_agent(
    llm,
    name="reviewer",
    system_prompt="You review work and provide constructive feedback"
)

# Workflow
task = "Build a web scraper for product prices"

# Step 1: Planner
print("=== PLANNING ===")
plan, planner = planner.chat_stateful(f"Create a plan for: {task}")
print(plan)

# Step 2: Executor
print("\n=== EXECUTION ===")
code, executor = executor.chat_stateful(f"Execute this plan:\n{plan}")
print(code)

# Step 3: Reviewer
print("\n=== REVIEW ===")
feedback, reviewer = reviewer.chat_stateful(f"Review this code:\n{code}")
print(feedback)

# Step 4: Planner refines based on feedback
print("\n=== REFINEMENT ===")
refined_plan, planner = planner.chat_stateful(
    f"Refine the plan based on this feedback:\n{feedback}"
)
print(refined_plan)
```

### Example 2: Multi-Agent Data Pipeline

Different agents handle different stages:

```python
from quiver.connectors import OpenAIChat
from quiver.morphisms import Transform
from quiver.traced import create_conversational_agent
from quiver.core.types import DataType
import os

StrType = DataType("Str", str)

# Create LLM
llm = OpenAIChat(
    api_key=os.getenv("OPENAI_API_KEY"),
    model="gpt-4",
    temperature=0.7
)

# Agent 1: Data Validator
validator_agent = create_conversational_agent(
    llm,
    system_prompt="You validate data quality and identify issues"
)

# Agent 2: Data Cleaner
cleaner_agent = create_conversational_agent(
    llm,
    system_prompt="You suggest data cleaning strategies"
)

# Agent 3: Analyst
analyst_agent = create_conversational_agent(
    llm,
    system_prompt="You analyze cleaned data and provide insights"
)

# Sample data
raw_data = """
customer_id,name,email,purchase_amount
1,John Doe,john@example.com,150.00
2,Jane Smith,JANE@EXAMPLE.COM,250.50
3,Bob,bob@invalid,50.00
4,Alice,alice@example.com,null
5,,charlie@example.com,300.00
"""

# Pipeline
print("=== VALIDATION ===")
validation, validator_agent = validator_agent.chat_stateful(
    f"Identify data quality issues in this CSV:\n{raw_data}"
)
print(validation)

print("\n=== CLEANING STRATEGY ===")
cleaning_plan, cleaner_agent = cleaner_agent.chat_stateful(
    f"Suggest how to clean this data given these issues:\n{validation}"
)
print(cleaning_plan)

print("\n=== ANALYSIS ===")
# Assume data is cleaned (in reality, you'd apply the cleaning)
cleaned_data = raw_data  # Placeholder
insights, analyst_agent = analyst_agent.chat_stateful(
    f"Analyze this cleaned data and provide insights:\n{cleaned_data}"
)
print(insights)
```

---

## Advanced Patterns

### Pattern: Conditional Processing

Use choice morphism for conditional logic:

```python
from quiver.morphisms import Transform
from quiver.core.types import DataType, Either, Left, Right
from quiver.effects import Effect

IntType = DataType("Int", int)
StrType = DataType("Str", str)

# Classify input
def classify(x: int) -> Either[int, str]:
    """Route even numbers left, odd numbers right."""
    if x % 2 == 0:
        return Left(x)
    else:
        return Right(str(x))

classifier = Transform(
    "classify",
    IntType,
    DataType("Either[Int,Str]", Either),
    classify
)

# Process even numbers
double = Transform("double", IntType, IntType, lambda x: x * 2)

# Process odd numbers
exclaim = Transform("exclaim", StrType, StrType, lambda s: f"{s}!")

# Choice morphism
processor = double ||| exclaim

# Compose
pipeline = classifier >> processor

# Execute
result1 = pipeline.execute(4)   # Even: 4 → Left(4) → 8
result2 = pipeline.execute(5)   # Odd: 5 → Right("5") → "5!"
```

### Pattern: Feedback Loop

Use traced morphisms for iteration:

```python
from quiver.traced import TracedMorphism, I
from quiver.morphisms import Transform
from quiver.core.types import DataType

IntType = DataType("Int", int)
PairType = IntType @ IntType

# Morphism that produces output + state update
def increment_with_count(x: int, count: int) -> tuple[int, int]:
    """Return (x+1, count+1)"""
    return (x + 1, count + 1)

step = Transform(
    "step",
    PairType,  # (value, count)
    PairType,  # (new_value, new_count)
    lambda pair: increment_with_count(pair[0], pair[1])
)

# Trace to create feedback
traced_step = TracedMorphism(step)

# Execute with initial state
initial = (0, 0)  # (value=0, count=0)
result = traced_step.execute(initial)
print(result)  # (1, 1)
```

These examples demonstrate the power and flexibility of Quiver's categorical composition framework. Mix and match patterns to build sophisticated data pipelines!
