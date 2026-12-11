# silentguard — our silent-error detection layer

This folder is the project's own work. `deva_ai/` is the starting system we compare against.

**Status:** `evaluation/`, `agent/` and first versions of `operators/` and `checks/` are built and tested; `monitor/` and `breaker/` only describe what will go in them.

```
question + data → agent → typed operator → checks → trust monitor → circuit breaker → answer or "cannot answer"
```

| Folder | Purpose | Record |
|---|---|---|
| [agent/](agent/) | Answers questions over data files | [05](../docs/implementation/05-analyst-agent.md) |
| [operators/](operators/) | Typed operators and the evidence log | [07](../docs/implementation/07-operators-and-checks.md) |
| [checks/](checks/) | Validation checks | [07](../docs/implementation/07-operators-and-checks.md) |
| [monitor/](monitor/) | Entropy / trust signal | [08](../docs/implementation/08-trust-and-breaker.md) |
| [breaker/](breaker/) | Stop, repair or refuse | [08](../docs/implementation/08-trust-and-breaker.md) |
| [evaluation/](evaluation/) | Scorers, metrics, corruption detection, failure sets | [03](../docs/implementation/03-evaluation.md), [04](../docs/implementation/04-corruption-detection.md), [06](../docs/implementation/06-failure-taxonomy.md) |
