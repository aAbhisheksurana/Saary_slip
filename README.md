# Salary Slip Generator

A desktop application for generating customized salary payslips for multiple firms and employees.

## Features

- **Multiple Firm Management**: Create and manage multiple companies/firms
- **Employee/Contractor Management**: Add and manage employees, contractors, and interns
- **Customizable Allowances & Deductions**: Define allowance and deduction types per firm
- **Payslip Generation**: Generate payslips with auto or manual calculation modes
- **PDF Export**: Generate professional PDF payslips with firm logos
- **Flexible Templates**: Customize payslip layouts per firm

## System Requirements

- Python 3.8+
- Windows, macOS, or Linux

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd salary-slip-generator
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

## Running the Application

```bash
python src/main.py
```

The application will:
- Initialize the SQLite database in `data/` directory
- Create necessary directories for logos and generated PDFs
- Open the main application window

## Project Structure

```
salary-slip-generator/
├── src/
│   ├── main.py                    # Entry point
│   └── app/
│       ├── config.py             # Configuration
│       ├── db/                    # Database layer
│       ├── models/                # SQLAlchemy ORM models
│       ├── repositories/          # Data access layer
│       ├── services/              # Business logic
│       ├── ui/                    # PyQt6 user interface
│       └── utils/                 # Utilities
├── tests/                         # Test suite
├── data/                          # Runtime data (git-ignored)
│   ├── salary_slip.db            # SQLite database
│   ├── logos/                    # Firm logos
│   └── generated_payslips/       # Generated PDF files
├── requirements.txt              # Python dependencies
└── README.md                     # This file
```

## Architecture

### Layered Architecture

```
UI Layer (PyQt6)
    ↓
Business Logic (Services)
    ↓
Data Access (Repositories)
    ↓
Database (SQLAlchemy + SQLite)
```

### Key Components

- **Models**: Database schemas (Firm, Employee, Payslip, etc.)
- **Repositories**: CRUD operations and data queries
- **Services**: Business logic (FirmService, EmployeeService, PayslipService)
- **CalculationEngine**: Handles payslip calculations
- **PDFGenerator**: Creates professional PDF payslips
- **UI**: PyQt6 interface with tabs for different functions

## Usage Guide

### 1. Add a Firm
- Go to "Firm Management" tab
- Click "Add Firm" button
- Fill in firm details (name, address, PAN, GST, etc.)
- Upload firm logo (optional)
- Click Save

### 2. Add Employees
- Go to "Employee Management" tab
- Select firm from dropdown
- Click "Add Employee" button
- Fill in employee details (name, designation, base pay, PAN, etc.)
- Click Save

### 3. Configure Allowances & Deductions
- In "Firm Management", configure allowance and deduction types
- Set calculation mode (Fixed or Percentage-based)
- Define default values

### 4. Generate Payslips
- Go to "Payslip Generation" tab
- Select firm and employees
- Choose month and year
- Select calculation mode (Auto or Manual)
- Click "Generate Payslips"
- PDFs will be saved to `data/generated_payslips/`

## Development

### Running Tests
```bash
pytest tests/
pytest tests/ -v  # Verbose output
pytest tests/ --cov  # With coverage report
```

### Code Style
- Use black for formatting: `black src/`
- Use isort for imports: `isort src/`
- Use flake8 for linting: `flake8 src/`

## Deployment

### Building Windows Executable
```bash
pip install pyinstaller
pyinstaller src/main.py --onefile --windowed --add-data "data:data"
```

The executable will be in `dist/main.exe`

## Database Schema

### Core Tables
- **firms**: Company information
- **employees**: Employee/contractor records
- **allowance_types**: Types of allowances per firm
- **deduction_types**: Types of deductions per firm
- **payslip_templates**: Customizable templates per firm
- **payslip_generations**: Generated payslip records
- **payslip_line_items**: Individual allowances and deductions per payslip

## Configuration

Edit `.env` file for:
- `DEBUG`: Enable debug logging (True/False)
- `TESTING`: Enable testing mode (True/False)

Edit `src/app/config.py` for:
- Application settings
- PDF page size and margins
- File size limits
- Date formats

## Troubleshooting

### Database Error
```
Error: database is locked
```
Solution: Close the application and try again. Only one instance should be running.

### Logo Not Showing in PDF
- Ensure logo file is valid (PNG or JPG)
- File size must be under 5MB
- Use `src/app/utils/validators.py` for validation

### PyQt6 Import Error
```
ModuleNotFoundError: No module named 'PyQt6'
```
Solution: Run `pip install -r requirements.txt`

## Contributing

1. Create a feature branch
2. Make changes
3. Write/update tests
4. Run tests: `pytest tests/`
5. Format code: `black src/`
6. Create pull request

## License

This project is created for ASKIN Softech.

## Support

For issues or questions, please contact the development team.
