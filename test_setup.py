#!/usr/bin/env python3
"""Test script to verify application setup."""

import sys
from pathlib import Path
from decimal import Decimal

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

def test_imports():
    """Test if all required modules can be imported."""
    print("Testing imports...")
    try:
        from app.config import Config
        print("✓ Config imported")

        from app.db import init_db, get_session
        print("✓ Database module imported")

        from app.models import Firm, Employee, PayslipGeneration
        print("✓ Models imported")

        from app.repositories import FirmRepository, EmployeeRepository
        print("✓ Repositories imported")

        from app.services import FirmService, EmployeeService, PayslipService
        print("✓ Services imported")

        from app.services import CalculationEngine, PDFGenerator
        print("✓ CalculationEngine and PDFGenerator imported")

        return True
    except ImportError as e:
        print(f"✗ Import error: {e}")
        return False


def test_database_init():
    """Test database initialization."""
    print("\nTesting database initialization...")
    try:
        from app.config import Config
        from app.db import init_db

        # Initialize database
        engine = init_db(Config.DATABASE_URI)
        print(f"✓ Database initialized at {Config.DATABASE_PATH}")

        # Verify tables exist
        from sqlalchemy import inspect

        inspector = inspect(engine)
        tables = inspector.get_table_names()

        expected_tables = [
            "firms",
            "employees",
            "allowance_types",
            "deduction_types",
            "payslip_templates",
            "payslip_generations",
            "payslip_line_items",
        ]

        missing_tables = [t for t in expected_tables if t not in tables]

        if missing_tables:
            print(f"✗ Missing tables: {missing_tables}")
            return False

        print(f"✓ All {len(expected_tables)} tables created successfully")
        return True

    except Exception as e:
        print(f"✗ Database initialization error: {e}")
        return False


def test_calculation_engine():
    """Test calculation engine."""
    print("\nTesting CalculationEngine...")
    try:
        from app.services import CalculationEngine

        basic_pay = Decimal("75000")

        # Test allowance calculation
        allowance_rules = [
            {"name": "HRA", "category": "percentage_of_basic", "default_value": Decimal("20")},
            {"name": "DA", "category": "fixed", "default_value": Decimal("5000")},
        ]

        allowances = CalculationEngine.calculate_allowances(basic_pay, allowance_rules)
        print(f"✓ Calculated allowances: {allowances}")

        # Test deduction calculation
        deduction_rules = [
            {"name": "PF", "category": "percentage_of_basic", "default_value": Decimal("12")},
        ]

        total_allowances = sum(allowances.values())
        deductions = CalculationEngine.calculate_deductions(
            basic_pay, total_allowances, deduction_rules
        )
        print(f"✓ Calculated deductions: {deductions}")

        # Test net pay calculation
        net_pay = CalculationEngine.calculate_net_pay(basic_pay, allowances, deductions)
        print(f"✓ Calculated net pay: {net_pay}")

        # Test amount to words
        words = CalculationEngine.convert_to_words(net_pay)
        print(f"✓ Amount in words: {words}")

        return True

    except Exception as e:
        print(f"✗ CalculationEngine error: {e}")
        return False


def test_file_structure():
    """Test if required directories exist."""
    print("\nTesting file structure...")
    try:
        from app.config import Config

        required_dirs = [
            Config.DATA_DIR,
            Config.LOGOS_DIR,
            Config.PDF_OUTPUT_DIR,
        ]

        all_exist = True
        for dir_path in required_dirs:
            if dir_path.exists():
                print(f"✓ Directory exists: {dir_path}")
            else:
                print(f"✗ Directory missing: {dir_path}")
                all_exist = False

        return all_exist

    except Exception as e:
        print(f"✗ File structure error: {e}")
        return False


def main():
    """Run all tests."""
    print("=" * 60)
    print("Salary Slip Generator - Setup Test")
    print("=" * 60)

    tests = [
        test_imports,
        test_database_init,
        test_calculation_engine,
        test_file_structure,
    ]

    results = []
    for test in tests:
        results.append(test())

    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)

    passed = sum(results)
    total = len(results)

    print(f"Passed: {passed}/{total}")

    if all(results):
        print("\n✓ All tests passed! Application is ready to run.")
        print("  Run: python src/main.py")
        return 0
    else:
        print("\n✗ Some tests failed. Please check the errors above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
