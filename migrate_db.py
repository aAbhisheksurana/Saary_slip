import sqlite3
import sys

def migrate():
    try:
        conn = sqlite3.connect('data/salary_slip.db')
        cursor = conn.cursor()
        
        # Check if employee column exists
        cursor.execute("PRAGMA table_info(employees)")
        columns = [col[1] for col in cursor.fetchall()]
        if 'tax_regime' not in columns:
            print("Adding tax_regime column to employees...")
            cursor.execute("ALTER TABLE employees ADD COLUMN tax_regime VARCHAR(20) DEFAULT 'Old'")

        # Check firm columns
        cursor.execute("PRAGMA table_info(firms)")
        firm_cols = [col[1] for col in cursor.fetchall()]
        if 'website' not in firm_cols:
            print("Adding website column to firms...")
            cursor.execute("ALTER TABLE firms ADD COLUMN website VARCHAR(255)")
        if 'hr_contact' not in firm_cols:
            print("Adding hr_contact column to firms...")
            cursor.execute("ALTER TABLE firms ADD COLUMN hr_contact VARCHAR(100)")
        if 'accounts_contact' not in firm_cols:
            print("Adding accounts_contact column to firms...")
            cursor.execute("ALTER TABLE firms ADD COLUMN accounts_contact VARCHAR(100)")

        conn.commit()
        print("Migration successful.")
    except Exception as e:
        print(f"Migration failed: {e}")
        sys.exit(1)
    finally:
        conn.close()

if __name__ == "__main__":
    migrate()
