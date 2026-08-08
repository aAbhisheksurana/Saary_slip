# Quick Start Guide

## 1. Install Dependencies

```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate

# On Windows:
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## 2. Run the Application

```bash
python src/main.py
```

The application will:
- Create a SQLite database at `data/salary_slip.db`
- Create necessary directories (`data/logos`, `data/generated_payslips`)
- Open the main window

## 3. First Steps in the Application

### Step 1: Create a Firm
1. Go to "Firm Management" tab
2. Click "Add Firm"
3. Fill in:
   - Firm Name (e.g., "ASKIN Softech")
   - Address
   - Phone
   - PAN Number
   - GST Number
4. Upload a logo (optional)
5. Save

### Step 2: Add Employees
1. Go to "Employee Management" tab
2. Select your firm from dropdown
3. Click "Add Employee"
4. Fill in:
   - Employee Name
   - Designation
   - Base Pay
   - PAN Number (optional)
   - Grade (optional)
5. Save

### Step 3: Configure Allowances (Optional)
For automatic payslip calculations, configure allowance types:
1. In Firm Management, click "Configure Allowances"
2. Add allowance types (e.g., HRA, DA, Transport Allowance)
3. Set calculation method (Fixed or Percentage of Base)
4. Set default values

### Step 4: Generate Payslips
1. Go to "Payslip Generation" tab
2. Select Firm
3. Select Month and Year
4. Select Employees (checkboxes)
5. Choose Calculation Mode:
   - **Auto**: Uses rules defined in Allowances/Deductions
   - **Manual**: Manually enter allowances and deductions
6. Click "Generate Payslips"
7. PDFs are saved to `data/generated_payslips/`

## 4. Generated Files

After generating payslips:
- PDF files are saved in: `data/generated_payslips/YYYY/MM/`
- Database is saved at: `data/salary_slip.db`
- Logos are saved at: `data/logos/`
- Logs are saved at: `logs/salary_slip_generator.log`

## 5. File Locations

```
salary-slip-generator/
├── data/
│   ├── salary_slip.db           # Database (auto-created)
│   ├── logos/                   # Firm logos (auto-created)
│   └── generated_payslips/      # Generated PDFs (auto-created)
├── logs/
│   └── salary_slip_generator.log  # Application logs
└── src/
    └── main.py                   # Entry point
```

## 6. Troubleshooting

### Issue: "ModuleNotFoundError: No module named 'PyQt6'"
**Solution**: Make sure dependencies are installed:
```bash
pip install -r requirements.txt
```

### Issue: "database is locked"
**Solution**: Close all instances of the application and try again.

### Issue: Logo doesn't appear in PDF
**Solution**: 
- Ensure logo is a valid image (PNG or JPG)
- File size must be under 5MB
- Verify image is not corrupted

### Issue: PDF generation fails
**Solution**:
- Check if `data/generated_payslips/` directory exists (created automatically)
- Verify disk space
- Check logs at `logs/salary_slip_generator.log`

## 7. Sample Data

To test the application quickly, you can:
1. Create a sample firm with the provided company details
2. Add a few sample employees
3. Set up basic allowances (Basic Salary, HRA)
4. Generate a payslip PDF

The payslip format matches the sample provided in the requirements, with fields for:
- Company details with logo
- Employee information
- Income details (allowances)
- Deductions
- Net payable amount
- Amount in words

## 8. Database Structure

The application uses SQLite with the following main tables:
- `firms`: Company/firm details
- `employees`: Employee and contractor records
- `allowance_types`: Types of allowances per firm
- `deduction_types`: Types of deductions per firm
- `payslip_generations`: Generated payslips
- `payslip_line_items`: Individual items in each payslip

## 9. Configuration

To customize the application:
1. Edit `src/app/config.py` for:
   - PDF page size and margins
   - Date formats
   - File size limits
   - Window dimensions

2. Edit `.env` file for:
   - `DEBUG=True` to enable debug logging
   - `TESTING=True` to enable test mode

## 10. Next Steps

After successful setup:
1. Create test firms and employees
2. Generate sample payslips
3. Verify PDF output matches requirements
4. Configure additional allowances/deductions as needed
5. Export and test in other applications

## Support

For issues or questions, refer to:
- `README.md` for detailed documentation
- `logs/salary_slip_generator.log` for error details
- Code comments in the source files
