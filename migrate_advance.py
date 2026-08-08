import sqlite3
import sys

def migrate():
    try:
        conn = sqlite3.connect('data/salary_slip.db')
        cursor = conn.cursor()
        
        # Check if columns exist
        cursor.execute("PRAGMA table_info(payslip_generations)")
        columns = [col[1] for col in cursor.fetchall()]
        
        new_cols = ['previous_advance', 'current_advance', 'advance_deduction', 'advance_balance']
        for col in new_cols:
            if col not in columns:
                print(f"Adding {col} column...")
                cursor.execute(f"ALTER TABLE payslip_generations ADD COLUMN {col} NUMERIC(12, 2) DEFAULT 0")
        
        conn.commit()
        print("Migration successful.")
    except Exception as e:
        print(f"Migration failed: {e}")
        sys.exit(1)
    finally:
        conn.close()

if __name__ == "__main__":
    migrate()
