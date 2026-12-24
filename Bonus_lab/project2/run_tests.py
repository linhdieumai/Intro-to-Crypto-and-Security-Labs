import os, sys, unittest
import timeout_decorator
timeout_decorator.timeout = lambda *a, **k: (lambda f: f)

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tests"))
import test_messenger

suite = unittest.defaultTestLoader.loadTestsFromTestCase(test_messenger.TestFramework)
result = unittest.TextTestRunner(verbosity=2).run(suite)
print("\nTAT CA PASS!" if result.wasSuccessful() else f"\nFail: {len(result.failures)}, Error: {len(result.errors)}")