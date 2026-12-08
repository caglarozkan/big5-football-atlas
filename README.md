# Big 5 Football Atlas | 2024/25

An interactive football analytics dashboard for exploring player performance, statistical relationships, and playing styles across Europe's five major football leagues during the 2024/25 season.

## Features

- Analysis of over 2,800 player records across five major leagues.
- 11 interactive data visualizations.
- Player performance comparisons and statistical analysis.
- Dynamic filters by league, position, age, and playing time.
- Machine learning-based player clustering and similarity analysis.
- Multiple dashboard themes.

## Data Visualizations

- Treemap
- Choropleth Map
- Quadrant Chart
- Sunburst Chart
- Parallel Coordinates
- Scatter Plot
- Sankey Diagram
- Radar Chart
- Diverging Bar Chart
- PCA Scatter Plot
- 3D Player Similarity Network

## Machine Learning

- **K-Means:** Identifies six distinct player profiles using 17 performance features.
- **PCA:** Reduces high-dimensional player statistics into a two-dimensional visualization.
- **Cosine Similarity:** Identifies players with similar statistical profiles.
- **StandardScaler:** Standardizes performance features before analysis.

## Technologies

Python · Streamlit · Plotly · Pandas · NumPy · Scikit-learn · SciPy · NetworkX

## Dataset

Football player statistics from the 2024/25 season, covering the Premier League, La Liga, Bundesliga, Serie A, and Ligue 1.

## Installation

Clone the repository:

```bash
git clone https://github.com/caglarozkan/big5-football-atlas.git
cd big5-football-atlas
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the application:

```bash
streamlit run app.py
```

## Project Structure

```text
big5-football-atlas/
├── app.py
├── common.py
├── part1.py
├── part2.py
├── part3.py
├── ml_charts.py
├── ml_shared.py
├── preprocess.py
├── run_dashboard.py
├── themes.py
├── requirements.txt
├── data/
├── static/
├── tests/
└── .streamlit/
```

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Streamlit-FF4B4B?logo=streamlit&logoColor=white)]
(https://big5-football-atlas.streamlit.app/)