# Movie Mood Analyzer & Analytics Dashboard 🎬📊

Movie Mood Analyzer is a beginner-friendly, clean Python web application that recommends movies based on a user's selected mood, logs queries into an SQLite database, and presents real-time data analysis and visualizations via a statistics dashboard.

This project is built purely using standard Python libraries, without external web frameworks (like Flask).

---

## 🌟 Key Features

1. **Standard Library Server**: Built using Python's built-in `http.server` module for zero-dependency web serving.
2. **Rule-Based Mood Mapping**: Maps user moods (`Happy`, `Sad`, `Excited`, `Romantic`, `Scared`) to movie genres (e.g., Happy -> Comedy, Family, Animation).
3. **Pandas Ingestion**:
   - Reads the raw dataset from `movies_raw.csv` via `pd.read_csv`.
   - Cleans the genres using Pandas.
   - Seeds the SQLite database (`movies.db`) using `DataFrame.to_sql()`.
4. **Data Logging (SQL Database)**: Logs each recommendation query to the SQLite table `recommendation_logs` in real time.
5. **Interactive Dashboard**: Computes SQL aggregated metrics (total requests, most active mood, and top recommended movie title) and displays them via AJAX.
6. **Matplotlib Visualizations**: Renders 3 custom charts in standard blue:
   - **Popular Mood Selections** (Bar chart).
   - **Recommended Movie Genres** (Horizontal bar chart).
   - **Database Rating Distribution** (Histogram).

---

## 📁 Project Structure

```text
├── app.py                  # Standard Python server (db setup, http.server handlers, charts, queries)
├── movies_raw.csv          # Curated starter movie dataset (50 titles with financial/rating metadata)
├── requirements.txt        # Python library dependencies (pandas, matplotlib)
├── index.html              # Main HTML page (landing view, mood selector)
├── dashboard.html          # Analytics Dashboard HTML page (stat KPIs & Matplotlib charts)
├── static/
│   ├── css/
│   │   └── style.css       # Custom stylesheet with light-theme premium variables
│   └── js/
│       ├── main.js        # Vanilla JS handling dynamic AJAX calls to recommend API
│       └── dashboard.js   # JS handling dynamic AJAX calls to stats API
```

---

## 🚀 How to Run the Project

### 1. Install Dependencies
Open your terminal in this directory and run:
```bash
pip install -r requirements.txt
```

### 2. Run the Application
Start the server by running:
```bash
python app.py
```
This runs the built-in HTTP server on:
```
http://localhost:5000
```

### 3. VS Code Integration (Optional)
- **Go Live (Live Server)**: You can right-click `index.html` and click **Open with Live Server** (Go Live). The AJAX script automatically handles CORS queries to the background Python API (port 5000).
- **Run & Debug**: Open this project in VS Code and press **F5** to start the backend server automatically!
