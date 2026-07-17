# Contributing to OpenMGCS

Thank you for your interest in contributing to the OpenMGCS Reuse Decision Platform!

## Getting Started

1. Fork the repository
2. Clone your fork: `git clone https://github.com/YOUR_USERNAME/openmgcs.git`
3. Install backend dependencies: `pip install -r requirements.txt`
4. Install frontend dependencies: `cd frontend && npm install`
5. Run tests: `pytest tests/ -v`

## Development Workflow

### Backend (Python)

```bash
# Run the API server
uvicorn mgcs_platform.api.main:app --reload --port 8000

# Run tests
pytest tests/test_v2_pipeline.py -v

# The Decision Core is independent — you can test it without the frontend:
python -c "from mgcs_platform.decision_core.pipeline import AssessmentPipeline; ..."
```

### Frontend (React/Next.js)

```bash
cd frontend
npm run dev        # Development server at localhost:5173
npm run build      # Production build
```

### Decision Profiles (YAML)

Scenario configurations live in `decision_profiles/`. To add a new scenario:

1. Copy an existing `scenario_*.yaml` as template
2. Adjust thresholds (mark `authority_status: research_demo` for unverified values)
3. Add to `scenario_library.yaml`
4. Run tests to verify

## How to Contribute

### Reporting Issues

- Use GitHub Issues for bug reports and feature requests
- Include: steps to reproduce, expected vs actual behavior, environment details

### Pull Request Process

1. Create a feature branch: `git checkout -b feature/your-feature`
2. Make your changes with clear commit messages
3. Add/update tests as needed
4. Ensure all tests pass: `pytest tests/ -v`
5. Submit a PR with a clear description

### Decision Strategy Plugins

To add a new decision strategy:

1. Create `mgcs_platform/decision_core/decision_strategies/your_strategy.py`
2. Implement the `DecisionStrategy` abstract interface
3. Register it: `StrategyRegistry.register(YourStrategy)`
4. Add tests in `tests/`

See `bayesian.py` for the reference implementation.

## Code of Conduct

Be respectful, collaborative, and constructive. We welcome contributors from all backgrounds and experience levels.

## Research Context

OpenMGCS is a research demonstrator. All contributions should maintain academic rigor — cite sources for thresholds, document assumptions, and preserve audit trails.
