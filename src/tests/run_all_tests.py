import os
import sys

base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if base_dir not in sys.path:
    sys.path.insert(0, base_dir)

from tests.test_schema import test_ddl_runs
from tests.test_staging_quality import test_staging_quality

print("1. Running test_ddl_runs()...")
test_ddl_runs()
print("   -> test_ddl_runs PASSED!")

print("2. Running test_staging_quality()...")
test_staging_quality()
print("   -> test_staging_quality PASSED!")

print("\n*** ALL UNIT AND QUALITY TESTS PASSED! ***")
