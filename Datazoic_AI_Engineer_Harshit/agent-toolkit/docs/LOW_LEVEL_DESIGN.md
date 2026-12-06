# Low-Level Design

## 1. Scope

This repository contains two implementations of the PayPal Agent Toolkit:

- `typescript/`: publishable Node.js package for AI SDK, LangChain, OpenAI, Bedrock, and MCP integrations.
- `python/`: publishable Python package for OpenAI, LangChain, CrewAI, and Bedrock integrations.

Both implementations preserve the public API, tool names, action behavior, and PayPal request payloads.

## 2. Component Architecture

```text
Agent framework
      |
      v
Framework adapter (toolkit/tool)
      |
      v
Configuration + action allow-list
      |
      v
Shared PayPal API dispatcher
      |
      v
PayPal HTTP client
      |
      v
PayPal REST API
```

### Framework adapters

Framework adapters translate framework-specific tool interfaces into the shared toolkit contract.
They must not construct PayPal request payloads or contain product-specific API routing logic.

### Configuration

Configuration contains an action allow-list and runtime context. Tool execution is enabled only when the
matching product and action are allowed. Runtime context controls environment selection, credentials,
request tracing, and optional SDK behavior.

### Shared API dispatcher

The shared API layer resolves a method name to one implementation and normalizes the framework-facing
result. Unknown methods and unsupported environment combinations return explicit errors.

### HTTP client

The HTTP client owns credential acquisition, base URL selection, authentication headers, request tracing,
and HTTP error propagation. Credentials and authorization headers must remain outside logs.

## 3. Python Structure

| Package area | Responsibility |
|---|---|
| `shared/` | Cross-framework configuration, HTTP client, tool registry, payload and parameter helpers |
| `shared/<domain>/` | Domain parameters, prompts, payload helpers, and tool handlers |
| `openai/` | OpenAI tool adapters |
| `langchain/` | LangChain tools, registry, and agent workflows |
| `crewai/` | CrewAI tool adapters |
| `bedrock/` | Amazon Bedrock tool adapters |

Domain handlers expose pure request construction where practical and delegate transport concerns to
`PayPalClient`.

## 4. TypeScript Structure

| Package area | Responsibility |
|---|---|
| `src/shared/` | Shared configuration, API dispatcher, PayPal client, tools, parameters, and prompts |
| `src/<framework>/` | Framework-specific exports and adapters |
| `src/modelcontextprotocol/` | MCP toolkit and server integration |

Public package entry points are emitted by `tsup` from `src/<framework>/index.ts`.

## 5. Request Lifecycle

1. The framework invokes an allowed tool.
2. Framework parameters are converted to the shared method arguments.
3. The API dispatcher validates the method and environment.
4. The domain handler transforms arguments into a PayPal payload.
5. The HTTP client adds authentication and context headers.
6. The PayPal response is returned to the framework.

## 6. Error Handling

- Invalid method names are treated as programmer/configuration errors.
- Authentication failures preserve a high-level, non-secret error.
- HTTP failures are propagated for framework-specific handling.
- Sensitive authorization values are masked by logging helpers.
- Domain handlers must not swallow exceptions unless they have a framework-required return contract.

## 7. Security and Secrets

- Never commit client secrets, access tokens, or tenant credentials.
- Use environment variables or a secret manager.
- Use sandbox configuration for non-production environments.
- Debug SDK logging must mask sensitive headers.
- Request and response logs must not be enabled for production payloads containing personal data without
  an approved retention policy.

## 8. Testing and Build Contract

### Python

```powershell
cd python
python -m pytest
python -m compileall -q paypal_agent_toolkit
python -m build
```

### TypeScript

```powershell
cd typescript
npm test
npm run typecheck
npm run build
```

## 9. Production Readiness Checklist

- Pin runtime dependencies and document supported language runtimes.
- Keep sandbox and production credentials isolated.
- Run unit tests and builds in CI before publication.
- Keep generated checkpoints, coverage reports, build outputs, and virtual environments untracked.
- Use application-level confirmation and authorization for side-effecting actions.
- Add structured observability around tool routing and HTTP outcomes.
- Add integration tests against a controlled PayPal sandbox environment.
