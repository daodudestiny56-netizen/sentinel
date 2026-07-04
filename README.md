# Project Sentinel - Prototype Setup Guide

This folder contains the complete, standalone prototype for Project Sentinel. It runs locally with no external dependencies and uses synthesized but realistic data to demonstrate the predictive risk and spares intelligence logic across 6 distinct asset types at 4 different plants.

## Folder Structure

- `/data_generation`: Scripts that generated the synthetic 90-day historian dataset and the spares reference dataset.
- `/model`: Scripts representing the risk-scoring engine (computes risk based on deviation from baselines) and the spares linkage logic.
- `/dashboard`: The interactive Streamlit dashboard.

## How to Run the Prototype

To run the dashboard locally for a demo, you just need Python installed.

### 1. Set up the environment
Open your terminal/command prompt in this folder (`sentinel`) and run:

**On Windows:**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**On Mac/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Generate the Data (Optional)
*Note: The CSV data files are already pre-generated in the root folder, so you can skip this step unless you want to re-run the simulation.*
```powershell
python data_generation/generate_data.py
python data_generation/generate_spares.py
python model/risk_model.py
python model/spares_linkage.py
```

### 3. Launch the Dashboard
Run this command from the root `sentinel` folder:
```powershell
streamlit run dashboard/app.py
```
This will automatically open the interactive dashboard in your default web browser (usually at `http://localhost:8501`).

## Troubleshooting
- If the dashboard shows "Data files not found", run the 4 Python commands in step 2.
- If you encounter Streamlit errors, ensure your virtual environment is activated before running the app.
