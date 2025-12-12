Verifying Transactional Programs using Symbolic Execution
=========================================
A tool that verifies robustness of applications against weak isolation levels.

### Usage:
```python
python verifier.py [-h] [--transactions TRANSACTIONS] [--objects OBJECTS] {ra,cc,pc,psi,si} file
```

Currently only supports programs written directly in WhileTxn3Addr. See `tests/input/bank.w3a` for an example.

### To do
- [ ] Implement translation from WhileTxn to WhileTxn3Addr
- [ ] Support loops
- [ ] Support multiple transaction arguments
- [ ] Support string keys
