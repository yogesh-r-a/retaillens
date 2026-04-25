# Retail Customer Purchase Pattern Analysis

A portfolio-ready Flask web application for analyzing retail transaction datasets with frequency analysis and market basket analysis using the Apriori algorithm.

## Features

- CSV upload with validation
- Dataset cleaning (null removal, duplicate removal, positive quantity filtering)
- Product frequency table and top-selling products
- Apriori-based market basket analysis with support, confidence, and lift
- Dashboard with Chart.js visualizations
- Automatically generated purchase insights
- Filter association rules by product name and support threshold
- Download product frequency and association rules reports as CSV
- Sample dataset included for quick testing
- Responsive UI with loading spinner

## Project Structure

```text
Retail_Customer_Purchase_Pattern_Analysis/
|-- app.py
|-- requirements.txt
|-- README.md
|-- templates/
|   |-- index.html
|   |-- upload.html
|   `-- dashboard.html
|-- static/
|   |-- style.css
|   |-- script.js
|   `-- data/
|       `-- sample_retail_transactions.csv
`-- uploads/
```

## Setup

1. Create a virtual environment:

   ```bash
   python -m venv venv
   ```

2. Activate it:

   ```bash
   venv\Scripts\activate
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Run the app:

   ```bash
   python app.py
   ```

5. Open the browser:

   ```text
   http://127.0.0.1:5000/
   ```

## CSV Format

The uploaded CSV must contain these columns:

- `InvoiceNo`
- `Product`
- `Quantity`
- `CustomerID`

## Notes

- Default minimum support is `0.02`
- Uploads are stored temporarily inside the `uploads/` folder
- Download reports from the dashboard after analysis
