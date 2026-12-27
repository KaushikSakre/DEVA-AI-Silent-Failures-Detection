# Circuit breaker

**Status: this folder holds no code.** A first breaker for DEVA's tools is in `silentguard/deva_eval/breaker.py`. It only halts, at a serious detector flag. It has been run on validation tables only.

Still planned for the agent: stop, repair a limited number of times, or refuse to answer when trust falls below a threshold.

Record: [08-trust-and-breaker.md](../../docs/implementation/08-trust-and-breaker.md)
