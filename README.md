# BatchBridge – Order-to-Audit Management System

**BatchBridge** is a centralized management platform designed for small food manufacturing businesses. It connects sales, billing, dispatch, inventory, production, costing, payments, and audit reporting in one system.

The platform aims to reduce manual record-keeping, improve stock visibility, track production performance, and provide reliable business reports.

## 🚀 Project Overview

Small food manufacturers often manage orders, stock, production, invoices, and payments using separate registers or spreadsheets. This makes it difficult to maintain accurate records and identify stock shortages, production losses, and outstanding payments.

BatchBridge addresses this problem by connecting the complete business workflow through a single platform.

## 🎯 Key Features

- **Role-Based Access:** Separate access for salesmen, factory administrators, production supervisors, accountants, and owners.
- **Sales Order Management:** Create, review, approve, and track customer orders.
- **GST Billing:** Generate GST invoices with appropriate CGST, SGST, or IGST calculations.
- **Inventory Management:** Track raw materials, packaging materials, and finished goods.
- **BOM-Based Production:** Manage Bill of Materials (BOM), material consumption, production output, and wastage.
- **Production Variance Analysis:** Compare planned production with actual output and identify unusual consumption.
- **Product Costing:** Calculate production costs using raw materials, packaging, labour, and utilities.
- **Purchase Management:** Record supplier purchases and update inventory.
- **Payment Tracking:** Record customer payments and monitor outstanding balances.
- **Reports and Exports:** Generate sales, stock, production, GST, and collection reports.
- **Audit Trail:** Maintain traceable records of important business operations.
- **Owner Dashboard:** View important business information, stock alerts, and production performance.

## 🔄 Main Business Workflows

### 1. Sales-to-Dispatch Workflow

Customer Order → Order Verification → GST Invoice → Dispatch → Finished Goods Stock Update → Payment Tracking

### 2. Production Workflow

Raw Material Purchase → Material Issue → Production Run → Actual Output and Wastage → Finished Goods Stock Update → Cost and Variance Analysis

### 3. Audit and Reporting Workflow

Sales Records + Purchase Records + Stock Ledger + Production Records + Payment Records → Monthly Reports

## 🛠️ Technology Stack

The planned technology stack includes:

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| Styling | Tailwind CSS, shadcn/ui |
| Backend | Supabase |
| Database | PostgreSQL |
| Authentication | Supabase Auth |
| Charts | Recharts |
| Icons | Lucide React |
| Version Control | Git and GitHub |

*The final technology stack should reflect the actual implementation in the repository.*

## 👥 User Roles

| Role | Responsibilities |
|---|---|
| Salesman | Create customer orders and track order status |
| Factory Admin | Verify orders, generate invoices, manage dispatch and payments |
| Production Supervisor | Manage raw materials, production runs, and wastage |
| Accountant / Auditor | View business records and generate reports |
| Owner | Monitor business performance and important alerts |

## 📦 Project Modules

1. Authentication and User Management
2. Dashboard and Analytics
3. Product and Customer Management
4. Raw Material and Supplier Management
5. Sales Order Management
6. GST Invoice Management
7. Purchase Management
8. Inventory and Stock Ledger
9. BOM and Production Management
10. Production Costing and Variance Analysis
11. Payment and Outstanding Management
12. Reports and Audit Trail

## 🧪 Benchmark Scenario

The application is designed around a sample Murukku manufacturing workflow.

The benchmark includes:
- Raw material purchase and inventory updates.
- Production of 200g Murukku packets.
- Planned versus actual production comparison.
- Material consumption and wastage tracking.
- Customer orders and GST invoice generation.
- Stock availability validation.
- Payment and outstanding balance tracking.
- Production cost-per-packet calculation.
- Monthly business report generation.

## ⚙️ Getting Started

The exact setup instructions will depend on the final implementation.

### Prerequisites

- Node.js and npm
- Git
- Supabase account and project

### Installation

```bash
git clone <your-github-repository-url>
cd BatchBridge
npm install
```

### Environment Configuration

Create a `.env` file using the variable names provided in `.env.example`.

Configure the required Supabase project URL and public client key.

Never commit private API keys, service-role keys, or database passwords to GitHub.

### Run the Application

```bash
npm run dev
```

Open the local URL displayed in your terminal.

*Database migrations, seed data, test accounts, and any additional setup instructions will be documented as the implementation is completed.*

## 🔐 Security and Data Integrity

- Role-based access control.
- Database-level access policies.
- Traceable business transactions.
- Inventory updates through stock transactions.
- Controlled invoice cancellation and correction.
- Secure handling of application credentials.

## 📊 Project Goals

- Centralize factory business operations.
- Improve inventory accuracy.
- Reduce manual calculations and record-keeping.
- Track production efficiency and material wastage.
- Improve visibility into product costs.
- Simplify monthly reporting and auditing.

## 🚧 Project Status

**Development in progress.**

This project is being developed as a software solution based on the Order-to-Audit System problem statement.

Features, screenshots, setup instructions, test results, and deployment details will be updated as development progresses.

## 👩‍💻 Author

Developed as an individual software project.

## 📄 License

License to be decided.
