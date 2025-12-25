# Compliance Module - LLM Integration Setup Guide

## Overview

The Compliance Module includes agentic AI capabilities that use Large Language Models (LLMs) for intelligent compliance assessment and security analysis. This guide explains how to set up LLM integration.

## Current Architecture

The module is designed as **LLM-agnostic**, meaning it can work with:
- **Mock LLM Mode** (default) - For testing and development
- **Claude/Anthropic** - For production deployment
- **OpenAI GPT** - Can be easily added
- **Local LLMs** - Via Ollama or similar

## Installation (Optional)

### Option 1: Using Claude (Recommended)

Install LangChain and Claude support:

```bash
# Using Poetry
poetry add langchain langchain-anthropic

# Using pip
pip install langchain langchain-anthropic
```

### Option 2: Using OpenAI

```bash
poetry add langchain langchain-openai
# or
pip install langchain langchain-openai
```

### Option 3: Development Only (No LLM)

The module works perfectly fine without LLM dependencies. It will use mock responses suitable for testing and development.

## Configuration

### 1. Set Environment Variables

For Claude/Anthropic:
```bash
export ANTHROPIC_API_KEY="sk-ant-..."
export LLM_MODEL="claude-3-5-sonnet-20241022"
export LLM_PROVIDER="anthropic"
```

For OpenAI:
```bash
export OPENAI_API_KEY="sk-..."
export LLM_MODEL="gpt-4"
export LLM_PROVIDER="openai"
```

For Development (No LLM):
```bash
export LLM_PROVIDER="mock"
export LLM_MODE="development"
```

### 2. Create Configuration File

Create `src/app/compliance/llm_config.py`:

```python
import os
from enum import Enum
from typing import Optional

class LLMProvider(str, Enum):
    MOCK = "mock"
    ANTHROPIC = "anthropic"
    OPENAI = "openai"
    LOCAL = "local"

class LLMConfig:
    """LLM Configuration"""
    
    PROVIDER = os.getenv("LLM_PROVIDER", "mock")
    MODEL = os.getenv("LLM_MODEL", "claude-3-5-sonnet-20241022")
    
    # Anthropic
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
    
    # OpenAI
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    
    # Local (Ollama)
    LOCAL_API_URL = os.getenv("LOCAL_LLM_URL", "http://localhost:11434")
    
    # Timeout and retry
    API_TIMEOUT = int(os.getenv("LLM_API_TIMEOUT", "30"))
    MAX_RETRIES = int(os.getenv("LLM_MAX_RETRIES", "3"))
    
    # Rate limiting
    REQUESTS_PER_MINUTE = int(os.getenv("LLM_RPM", "30"))
    
    # Development
    MOCK_RESPONSES = os.getenv("LLM_MOCK_RESPONSES", "false").lower() == "true"

config = LLMConfig()
```

## Integration Steps

### Step 1: Update Agentic AI Module

Modify `src/app/compliance/agentic_ai.py` to support multiple LLM providers:

```python
from typing import Optional
from abc import ABC, abstractmethod
from .llm_config import LLMConfig

class LLMInterface(ABC):
    """Abstract LLM interface"""
    
    @abstractmethod
    async def analyze(self, prompt: str) -> str:
        """Analyze text using LLM"""
        pass

class MockLLM(LLMInterface):
    """Mock LLM for testing"""
    
    async def analyze(self, prompt: str) -> str:
        return f"Mock analysis of: {prompt[:50]}..."

class ClaudeLLM(LLMInterface):
    """Claude/Anthropic LLM"""
    
    def __init__(self):
        from langchain_anthropic import ChatAnthropic
        self.client = ChatAnthropic(
            api_key=LLMConfig.ANTHROPIC_API_KEY,
            model=LLMConfig.MODEL,
            timeout=LLMConfig.API_TIMEOUT
        )
    
    async def analyze(self, prompt: str) -> str:
        response = await self.client.ainvoke(prompt)
        return response.content

class ComplianceAgent(ABC):
    """Base agent with LLM support"""
    
    def __init__(self, agent_name: str):
        self.agent_name = agent_name
        self.llm = self._get_llm_instance()
    
    def _get_llm_instance(self) -> LLMInterface:
        """Get LLM instance based on configuration"""
        provider = LLMConfig.PROVIDER.lower()
        
        if provider == "mock":
            return MockLLM()
        elif provider == "anthropic":
            return ClaudeLLM()
        elif provider == "openai":
            return OpenAILLM()  # Implement similar to Claude
        else:
            return MockLLM()  # Default to mock
    
    async def analyze(self, prompt: str) -> str:
        """Analyze using LLM"""
        return await self.llm.analyze(prompt)
```

### Step 2: Update Environment-Specific Configs

Create `.env.example`:
```bash
# LLM Configuration
LLM_PROVIDER=mock  # mock, anthropic, openai, local
LLM_MODEL=claude-3-5-sonnet-20241022
ANTHROPIC_API_KEY=
OPENAI_API_KEY=
LLM_MOCK_RESPONSES=false
LLM_API_TIMEOUT=30
LLM_MAX_RETRIES=3
```

Create `.env.production`:
```bash
LLM_PROVIDER=anthropic
LLM_MODEL=claude-3-5-sonnet-20241022
ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}
LLM_API_TIMEOUT=60
LLM_MAX_RETRIES=5
```

Create `.env.development`:
```bash
LLM_PROVIDER=mock
LLM_MOCK_RESPONSES=true
```

## Option 1: Claude/Anthropic Setup

### Installation

```bash
poetry add langchain langchain-anthropic
```

### Configuration

1. Get API Key from https://console.anthropic.com
2. Set environment variable:
```bash
export ANTHROPIC_API_KEY="sk-ant-xxxxx"
```

### Usage

```python
from langchain_anthropic import ChatAnthropic

llm = ChatAnthropic(
    api_key="your-api-key",
    model="claude-3-5-sonnet-20241022"
)

response = llm.invoke("Analyze HIPAA compliance...")
```

## Option 2: OpenAI Setup

### Installation

```bash
poetry add langchain langchain-openai
```

### Configuration

1. Get API Key from https://platform.openai.com
2. Set environment variable:
```bash
export OPENAI_API_KEY="sk-..."
```

## Option 3: Local LLM (Ollama)

### Installation

1. Install Ollama: https://ollama.ai
2. Pull a model: `ollama pull mistral`
3. Start Ollama: `ollama serve`

### Configuration

```bash
export LLM_PROVIDER=local
export LOCAL_LLM_URL=http://localhost:11434
export LLM_MODEL=mistral
```

## Option 4: Development Mode (No LLM)

No additional setup required. The module uses mock responses by default.

### Features in Mock Mode

- ✅ All endpoints work
- ✅ Returns realistic mock data
- ✅ No API calls or costs
- ✅ Perfect for testing
- ❌ No actual AI analysis (uses templates)

## Testing LLM Integration

### Test Mock LLM

```python
import asyncio
from src.app.compliance.agentic_ai import HIPAAComplianceAgent, ComplianceCheckState

async def test_hipaa():
    agent = HIPAAComplianceAgent("test-hipaa")
    state = ComplianceCheckState(
        account_id="test-account",
        framework="HIPAA",
        query="Test assessment"
    )
    result = await agent.assess(state)
    print(f"Score: {result.assessment_score}")
    print(f"Risk: {result.risk_rating}")

asyncio.run(test_hipaa())
```

### Test Claude LLM

```bash
# 1. Set up environment
export LLM_PROVIDER=anthropic
export ANTHROPIC_API_KEY="sk-ant-..."

# 2. Run test
python -c "
import asyncio
from src.app.compliance.agentic_ai import HIPAAComplianceAgent, ComplianceCheckState

async def test():
    agent = HIPAAComplianceAgent('test')
    state = ComplianceCheckState(account_id='aws-1', framework='HIPAA', query='test')
    result = await agent.assess(state)
    print(f'Score: {result.assessment_score}')

asyncio.run(test())
"
```

## Docker Deployment

### Dockerfile with LLM Support

```dockerfile
FROM python:3.12-slim

WORKDIR /app

# Install dependencies
RUN apt-get update && apt-get install -y postgresql-client

# Copy requirements
COPY pyproject.toml poetry.lock ./

# Install Poetry
RUN pip install poetry

# Install dependencies (including optional LLM deps)
RUN poetry config virtualenvs.create false && \
    poetry install --no-root --no-interaction --no-ansi

# Copy application
COPY src/ ./src/

# Environment
ENV LLM_PROVIDER=anthropic
ENV PYTHONUNBUFFERED=1

# Run
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Docker Compose with LLM

```yaml
version: '3.9'

services:
  account-service:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://user:pass@db:5432/compliance
      - LLM_PROVIDER=anthropic
      - ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}
      - LLM_MODEL=claude-3-5-sonnet-20241022
    depends_on:
      - db

  db:
    image: postgres:15
    environment:
      - POSTGRES_PASSWORD=password
      - POSTGRES_DB=compliance
```

## Kubernetes with Secrets

### Create Secret

```bash
kubectl create secret generic compliance-secrets \
  --from-literal=anthropic-api-key="sk-ant-..." \
  --from-literal=database-url="postgresql://..."
```

### Deployment with Secrets

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: account-service
spec:
  template:
    spec:
      containers:
      - name: app
        env:
        - name: ANTHROPIC_API_KEY
          valueFrom:
            secretKeyRef:
              name: compliance-secrets
              key: anthropic-api-key
        - name: LLM_PROVIDER
          value: "anthropic"
```

## Cost Estimation

### Claude (Anthropic)

- Input: $3 per 1M tokens
- Output: $15 per 1M tokens
- Typical assessment: 500-1000 tokens
- Estimated cost: $0.01-0.02 per assessment

### GPT-4 (OpenAI)

- Input: $0.03 per 1K tokens
- Output: $0.06 per 1K tokens
- Estimated cost: $0.05-0.10 per assessment

### Local/Mock

- Cost: $0 (free)
- Best for: Development, testing

## Troubleshooting

### Issue: API Key Not Found

```
Error: ANTHROPIC_API_KEY not configured
```

Solution:
```bash
export ANTHROPIC_API_KEY="sk-ant-xxxxx"
```

### Issue: Rate Limit Exceeded

```
Error: rate_limit_exceeded
```

Solution: Implement exponential backoff or increase plan

### Issue: Timeout

```
Error: Request timeout after 30 seconds
```

Solution:
```bash
export LLM_API_TIMEOUT=60
```

### Issue: Invalid Model Name

```
Error: Model claude-2 not found
```

Solution: Use correct model name:
```bash
export LLM_MODEL=claude-3-5-sonnet-20241022
```

## Production Checklist

- [ ] API keys secured in secrets manager
- [ ] Rate limiting configured
- [ ] Error handling tested
- [ ] Fallback to mock mode available
- [ ] Costs monitored
- [ ] Logging configured
- [ ] Timeouts appropriate
- [ ] Retries implemented
- [ ] Load testing completed
- [ ] Alerts configured

## References

- [Anthropic Documentation](https://docs.anthropic.com)
- [LangChain Documentation](https://docs.langchain.com)
- [OpenAI API Documentation](https://platform.openai.com/docs)
- [Ollama Documentation](https://ollama.ai)

---

**Note**: The Compliance Module is fully functional without LLM integration. Mock mode provides realistic test data for development and testing purposes.
