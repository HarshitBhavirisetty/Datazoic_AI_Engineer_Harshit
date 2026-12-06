# Scalable Agentic AI System – PayPal Agent Toolkit

## 1. Project Overview

The project implements a scalable agentic AI system using the PayPal Agent Toolkit. It enables users to interact with PayPal capabilities through natural language without exposing the entire API catalog to the LLM.

The architecture uses semantic tool discovery, specialized agents, Retrieval-Augmented Generation (RAG), System Search, persistent conversation memory, and error handling.

**Primary objective:** Efficiently discover and select relevant tools from a growing API catalog while maintaining context, reliability, and observability.

## Repository documentation

- [Low-level design](./docs/LOW_LEVEL_DESIGN.md)

## 2. Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| Agent framework | LangChain |
| Workflow orchestration | LangGraph |
| LLM | Groq – GPT-OSS-120B |
| Embedding model | Sentence Transformers – all-MiniLM-L6-v2 |
| Vector database | FAISS |
| Conversation persistence | SQLite |
| API integration | PayPal Agent Toolkit |
| Observability | LangSmith |
| Environment configuration | Python dotenv |

## 3. System Architecture

### High-level architecture

User Query → Supervisor → Specialized Agent → Relevant Tools / Knowledge → Response

The supervisor identifies the user's intent and routes the request to the appropriate agent.

### Main components

**1. Supervisor Agent**
- Analyzes incoming user queries.
- Identifies the appropriate category.
- Routes requests to specialized agents.
- Supports invoice, payment, dispute, reporting, knowledge, system search, general and memory recall workflows.

**2. Tool Registry**
- Maintains metadata about registered PayPal tools.
- Generates semantic embeddings for tool descriptions.
- Uses FAISS similarity search to identify relevant tools.
- Filters and ranks tools based on query relevance.
- Provides only selected tools to the agent rather than exposing the entire catalog.

**3. Specialized Agents**
- Invoice Agent: Creates, retrieves, lists and sends invoices.
- Payment Agent: Handles order-related operations.
- Dispute Agent: Discovers and handles dispute operations.
- Reports Agent: Supports reporting and merchant insights.
- General Agent: Handles general requests.

**4. RAG Knowledge Agent**
- Loads PayPal documentation.
- Splits documentation into chunks.
- Generates embeddings using Sentence Transformers.
- Stores vectors in FAISS.
- Retrieves relevant documents for user questions.
- Uses Groq to generate answers grounded in retrieved context.
- Abstains when the supplied documentation does not contain the answer.

**5. System Search Agent**
- Searches registered system capabilities.
- Lists tools by category.
- Supports category aliases such as invoice and billing.
- Lists all registered tools.
- Reports the number of registered tools.
- Discovers capabilities without executing the underlying APIs.

**6. Conversation Memory**
- Maintains conversation history.
- Extracts useful information such as previously requested amounts.
- Uses LangGraph checkpoints with SQLite persistence.
- Restores conversation state across application restarts using the same thread ID.

**7. Error Handling**
- Classifies transient and permanent errors.
- Supports retry logic with exponential backoff for selected operations.
- Avoids automatically retrying potentially side-effecting operations.
- Returns safe error messages.

**8. Observability**
- Uses LangSmith tracing to monitor application execution and inspect agent activity.

## 4. Tool Discovery and Scalability

Instead of providing all registered APIs to the LLM, the system uses semantic search to identify relevant tools.

Workflow:

1. Receive user query.
2. Generate query embedding.
3. Search the FAISS tool index.
4. Apply category and action filtering.
5. Rank relevant tools.
6. Return the top matching tools.
7. Provide selected tools to the specialized agent.

This reduces unnecessary tool exposure and helps prevent confusion when the API catalog grows.

## 5. Evaluation Results

### RAG evaluation

Seven test cases were evaluated.

| Metric | Result |
|---|---:|
| Retrieval accuracy | 100% |
| Supported answer pass rate | 100% |
| Unsupported question abstention | 100% |

These are initial results from a small evaluation dataset using expected-source matching, concept matching and abstention phrase checks.

### Tool discovery scalability benchmark

| Synthetic catalog size | Accuracy | Average search latency |
|---:|---:|---:|
| 50 | 100% | 0.098 ms |
| 100 | 100% | 0.127 ms |
| 500 | 100% | 0.429 ms |
| 1,000 | 100% | 1.339 ms |

The benchmark used two representative queries and synthetic tool metadata alongside the real tools. These results demonstrate the prototype's metadata retrieval behavior, not production API throughput or performance with thousands of real APIs.

### Routing and tool selection evaluation

- Routing accuracy: 100% (6/6).
- Tool selection accuracy: 100% (4/4).
- Tool discovery recall: 100% (7/7).

### Error handling validation

Tests verified:
- Transient error retries.
- Permanent error handling.
- No automatic retry for a simulated payment-like operation.
- Correct error classification.

## 6. Conversation Memory Validation

A user initially requested an invoice for $50.

The application was closed and restarted. The user then asked:

"What amount did I initially request?"

The system retrieved the original $50 request from the persisted SQLite conversation state.

This demonstrated conversation checkpoint recovery across application restarts.

## 7. Project Execution

Activate the Python virtual environment and navigate to the Python project directory.

Run the integrated application:

`python -m paypal_agent_toolkit.langchain.integrated_app`

Run RAG evaluation:

`python -m paypal_agent_toolkit.langchain.rag_evaluation`

Run tool discovery tests:

`python -m paypal_agent_toolkit.langchain.test_system_search`

Run scalability benchmark:

`python -m paypal_agent_toolkit.langchain.scalability_test`

Run error handling tests:

`python -m paypal_agent_toolkit.langchain.test_error_handling`

Run routing and tool selection evaluation:

`python -m paypal_agent_toolkit.langchain.evaluation`

## 8. Current Limitations

- The knowledge base contains a small sample of PayPal documentation rather than the complete official documentation.
- The scalability benchmark uses synthetic tool metadata and a limited query set.
- RAG evaluation uses lightweight automated checks and does not establish zero hallucinations.
- The prototype does not yet establish production-level multi-user isolation, concurrency or transaction reliability.
- Prompt-based confirmation should be supplemented by application-level authorization before production use.

## 9. Conclusion

The project demonstrates a modular agentic architecture that combines semantic tool discovery, specialized agents, RAG, System Search, persistent memory and observability.

The architecture avoids exposing large tool catalogs directly to the LLM and provides a foundation for expanding the system to additional APIs and services.

The implementation demonstrates the core principles of scalable agentic system design, including intelligent routing, context management, retrieval-based knowledge access, error handling and evaluation.
