# HRM Attendance Backend

## Project Overview

HRM Attendance is a backend system built with Django and Django REST Framework (DRF) to manage employee attendance, leaves, payroll, notifications, and audit logs. It supports JWT authentication with email login and role-based access control (employee, manager, HR, admin). The system connects to a MySQL database and exposes RESTful API endpoints with OpenAPI schema for easy integration.

## Features

- JWT-based authentication with email login.
- Role-based access control (employee, manager, HR, admin).
- Complete CRUD operations for Employees, Offices, Departments, Shifts, Attendance, HourlyLogs, Leaves, Penalties, PayrollRecords, Notifications, and AuditLogs.
- Business rules enforcing 8 working hours per day, leave approval workflows, and penalty management.
- Admin dashboard endpoints showing employees count, attendance stats, and payroll summaries.
- OpenAPI schema documentation available via Swagger and Redoc.
- Unit test stubs for models and API endpoints.
- Ready for local development with Docker and virtual environments.

## Prerequisites

- Python 3.10 or higher
- MySQL Server (configured and accessible)
- Docker (optional, for containerized development)
- Git (to clone the repository)

## Installation and Setup

1. **Clone the repository**

   