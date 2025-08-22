# Course Project: Stock Market Analytics

## Problem Description

The objective of this project is to develop an end-to-end algorithmic trading strategy for companies included in the Russell 2000 Index. This index represents a broad spectrum of small-cap stocks in the U.S. market, offering a diverse and challenging environment for building and testing a trading model.

The core problem is to predict future stock returns for these companies and to build a trading strategy based on these predictions. The project will involve the entire machine learning pipeline, from data acquisition and feature engineering to model training, simulation, and automation.

The ultimate goal is to create a robust and profitable trading strategy that can outperform a benchmark index, such as the S&P 500, on a risk-adjusted basis. The project will also explore the nuances of trading in the small-cap space, which may include factors like lower liquidity and higher volatility compared to large-cap stocks. The developed solution should be automated to a degree that it can be run periodically to generate new trading signals.

## Project Structure

- `main.ipynb`: The main notebook for executing the entire project pipeline.
- `requirements.txt`: A list of python dependencies for this project. Install them using `pip install -r requirements.txt`.
- `notebooks/`: This directory contains Jupyter notebooks for research and experimentation.
  - `stock_market_analytics_project.ipynb`: A notebook with detailed research and analysis.
  - `main.ipynb`: A notebook that orchestrates the entire pipeline.
- `src/`: This directory contains the python source code for the project, organized into modules.
  - `collect_data_from_sources.py`: A script to collect data from various sources.
  - `get_sec_data.py`: A script to fetch data from the SEC EDGAR database.
  - `get_talib_data.py`: A script to generate technical analysis features using the TA-Lib library.
  - `train_model.py`: A script for training the machine learning model.
  - `simulation.py`: A script to simulate the trading strategy and evaluate its performance.

## Pipeline Execution

The entire pipeline can be launched from the `main.ipynb` notebook in the root directory. This notebook imports the necessary modules from the `src` directory and executes the steps of the pipeline in a sequential manner, from data collection to simulation.
