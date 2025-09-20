# Business Settlement Calculator

## Overview

This is a professional mediation tool designed to assist legal professionals and mediators in calculating and analyzing business dispute settlements. The application provides a comprehensive framework for evaluating different settlement scenarios, comparing them against litigation alternatives, and generating detailed analysis reports. Built with Streamlit for an intuitive web interface, the tool incorporates multiple valuation methodologies including asset-based, income-based, and market-based approaches to ensure accurate settlement calculations.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Frontend Architecture
The application uses Streamlit as the primary web framework, providing a multi-tab interface that organizes functionality into logical sections: Settlement Input, Calculations, Analysis, and Summary Report. The interface is designed with a wide layout and expandable sidebar for enhanced user experience. The frontend handles real-time input validation and interactive data visualization using Plotly for charts and graphs.

### Backend Architecture
The core business logic is implemented through a modular architecture with three main components:

1. **BusinessSettlementCalculator Class** - The central calculation engine that handles multiple valuation methodologies (asset, income, and market approaches) with configurable weighting systems. This class processes complex financial data and applies various adjustment factors to generate accurate settlement valuations.

2. **Input Validation System** - A comprehensive validation module that performs financial input validation, business logic checks, settlement parameter validation, and consistency verification across all user inputs. The validator returns structured error and warning messages to guide users.

3. **Session State Management** - Utilizes Streamlit's session state to maintain calculator instances and user data across different tabs and interactions, ensuring data persistence throughout the user session.

### Data Processing
The system processes various financial metrics including annual revenue, gross profit, net income, EBITDA, total assets, and liabilities. It applies weighted valuation methodologies and supports structured payment scenarios with present value calculations. The calculator incorporates risk factors, probability assessments, and time-value-of-money calculations for comprehensive settlement analysis.

### User Interface Components
The application features a tabbed interface with form-based input collection, real-time validation feedback, interactive charts and visualizations, and downloadable summary reports. Input forms are organized into logical sections covering business information, financial parameters, settlement scenarios, and litigation alternatives.

## External Dependencies

### Core Framework Dependencies
- **Streamlit** - Primary web application framework for creating the user interface
- **Pandas** - Data manipulation and analysis for handling financial datasets
- **NumPy** - Numerical computing for mathematical calculations and statistical analysis

### Visualization Dependencies
- **Plotly Express** - High-level plotting interface for creating interactive charts
- **Plotly Graph Objects** - Low-level plotting interface for custom visualizations and advanced chart configurations

### Data Processing
The system relies on Python's built-in libraries for data validation, mathematical operations, and financial calculations. No external databases or APIs are currently integrated, making it a self-contained application suitable for sensitive legal and financial data processing.