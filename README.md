# CensusScope

**[Open the live demo ↗](https://censusscope.streamlit.app/)** · [Run locally](#run-locally) · [Data notes](#data-notes)

CensusScope lets you explore India’s 2011 Census, from a national map down to individual districts. Compare **90 indicators** across **35 states and union territories** and **640 districts**.

In 2011, **1.35%** of households in Uttar Pradesh had internet access. That figure ranged from **0.24%** in Shrawasti to **10.43%** in Gautam Buddha Nagar. In Lucknow, it was **6.45%**.

[![CensusScope showing household internet access across Uttar Pradesh, with a district map and the eight highest-ranked districts](docs/district-internet-access.png)](https://censusscope.streamlit.app/)

To reproduce this view, choose **Household amenities → Internet access** in **State analysis**, then select **Uttar Pradesh** on the map.

## Explore the dashboard

| View | What you can do |
| --- | --- |
| **State analysis** | Rank states and UTs, select a bar to see the age breakdown, and explore correlations between indicators. |
| **District analysis** | Compare districts on a map, plot two indicators against each other, and search or download records as CSV. |
| **Comparison** | Select two to six states or UTs, compare their values with India’s overall figure, and see how their percentile ranks differ across indicators. |

The comparison view also includes a what-if scenario. Move the slider to see how values below the 90th percentile would change if they closed part of that gap. It illustrates the size of the gap using only 2011 data.

## Run locally

The app was tested with Python 3.12. The repository includes the data and map files, so you can run the dashboard without API keys or a database.

```bash
git clone https://github.com/Aditya-6561/CensusScope.git
cd CensusScope
python -m venv .venv
```

Activate the virtual environment for your shell.

| Shell | Command |
| --- | --- |
| macOS or Linux (bash, zsh) | `source .venv/bin/activate` |
| Windows PowerShell | `.\.venv\Scripts\Activate.ps1` |

Install the dependencies and start Streamlit from the repository root.

```bash
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

Open [localhost:8501](http://localhost:8501) in your browser. The live app uses [`streamlit_app.py`](streamlit_app.py). The older Dash scripts are separate and use different dependencies.

## Data notes

- **Counts and percentages.** CensusScope reads the [state totals](statewiseaggregated.csv) and [district records](districtwise_data_percentages11_incsv.csv). It calculates national percentages from combined counts. For internet access, that means dividing the number of connected households by the total number of households across India.
- **Literacy.** The *Literate population* indicator includes children under seven in the denominator. This differs from the literacy rate for people aged seven and above.
- **Geography.** The tables follow the 2011 state groupings. Andhra Pradesh includes Telangana, and Jammu and Kashmir includes Ladakh. Some boundaries in the [India map](india.json) and district GeoJSON files reflect later changes.
- **Map coverage.** The app matches districts within each state by name or census code. It can map 592 of 640 district records. All 640 remain available in rankings, tables and CSV exports.

Built with Python, Streamlit, Plotly, pandas, NumPy and Shapely. See [`requirements.txt`](requirements.txt) for the tested versions.

**Author** · [Aditya Narayan](https://github.com/Aditya-6561)
