import os
import json
import sqlite3
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
import pandas as pd

# Matplotlib configuration (using Agg backend for thread-safety in web server environment)
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

PORT = 5000
# Place the SQLite DB outside the project workspace to avoid file-watch reloads
DB_DIR = os.path.join(os.path.expanduser('~'), '.movie_mood_analyzer')
os.makedirs(DB_DIR, exist_ok=True)
DB_PATH = os.path.join(DB_DIR, 'movies.db')

# Mood-to-Genre mapping dictionary
MOOD_MAP = {
    "happy": ["Comedy", "Family", "Animation"],
    "sad": ["Drama"],
    "excited": ["Action", "Adventure", "Sci-Fi", "Science Fiction"],
    "romantic": ["Romance"],
    "scared": ["Horror"]
}

# Conflict genres to avoid mismatched movie vibes for each mood
CONFLICTS = {
    "happy": ["Horror", "Thriller", "War"],
    "sad": ["Action", "Science Fiction", "Adventure", "Comedy"],
    "excited": [],
    "romantic": ["Horror", "Action", "Science Fiction", "Thriller", "War"],
    "scared": ["Comedy", "Romance", "Family", "Action", "Adventure"]
}

def clean_genres(genres_val):
    """Parses standard comma-separated text or JSON-like strings in the genres column."""
    if pd.isna(genres_val) or not genres_val:
        return ""
    genres_val = str(genres_val).strip()
    if genres_val.startswith('['):
        try:
            g_list = json.loads(genres_val)
            return ", ".join([g['name'] for g in g_list if 'name' in g])
        except Exception:
            pass
    return genres_val

def init_db():
    """Initializes the database and seeds it from movies_raw.csv if empty."""
    # Ensure DB directory exists (in case DB_PATH was updated)
    db_dir = os.path.dirname(DB_PATH)
    if db_dir and not os.path.exists(db_dir):
        os.makedirs(db_dir, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 1. Create movies table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS movies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            genres TEXT,
            release_year INTEGER,
            vote_average REAL,
            vote_count INTEGER,
            director TEXT,
            budget INTEGER,
            revenue INTEGER,
            overview TEXT
        )
    ''')
    
    # 2. Create recommendation_logs table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS recommendation_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            mood TEXT NOT NULL,
            movie_title TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    
    # 3. Check if table is empty and seed
    cursor.execute("SELECT COUNT(*) FROM movies")
    count = cursor.fetchone()[0]
    if count == 0:
        raw_csv_path = 'movies_raw_tmdb.csv'
        if os.path.exists(raw_csv_path):
            print(f"Seeding SQLite database from {raw_csv_path}...")
            df = pd.read_csv(raw_csv_path)
            
            # Clean dataframe values using pandas
            df['genres'] = df['genres'].apply(clean_genres)
            df['release_year'] = pd.to_numeric(df['release_year'], errors='coerce').fillna(0).astype(int)
            df['vote_average'] = pd.to_numeric(df['vote_average'], errors='coerce').fillna(0.0).astype(float)
            df['vote_count'] = pd.to_numeric(df['vote_count'], errors='coerce').fillna(0).astype(int)
            df['director'] = df['director'].fillna("Unknown")
            df['budget'] = pd.to_numeric(df['budget'], errors='coerce').fillna(0).astype(int)
            df['revenue'] = pd.to_numeric(df['revenue'], errors='coerce').fillna(0).astype(int)
            df['overview'] = df['overview'].fillna("No description available.")
            
            # Save into SQLite using pandas to_sql
            df.to_sql('movies', conn, if_exists='append', index=False)
            print(f"Successfully seeded {len(df)} movies.")
        else:
            print(f"Warning: {raw_csv_path} file not found. Database is unseeded.")
            
    conn.close()

from io import BytesIO

def chart_bytes(chart_name, conn):
    """Return PNG bytes for the requested chart name (mood, genre, rating)."""
    buf = BytesIO()
    # Mood distribution
    if chart_name.endswith('mood_chart.png'):
        df_mood = pd.read_sql_query(
            "SELECT mood, COUNT(*) as count FROM recommendation_logs GROUP BY mood ORDER BY count DESC", conn
        )
        fig, ax = plt.subplots(figsize=(6, 4.2))
        if not df_mood.empty:
            moods = [m.capitalize() for m in df_mood['mood']]
            counts = df_mood['count']
            bars = ax.bar(moods, counts, color='tab:blue', edgecolor='none', width=0.5)
            for bar in bars:
                height = bar.get_height()
                ax.annotate(f'{int(height)}', xy=(bar.get_x() + bar.get_width() / 2, height), xytext=(0, 3), textcoords="offset points", ha='center', va='bottom', fontweight='bold', color='#1e293b')
        else:
            ax.text(0.5, 0.5, 'No recommendation data logged yet', ha='center', va='center', color='#64748b')
        ax.set_title('Popular Mood Selections', fontsize=12, fontweight='bold', pad=15, color='#0f172a')
        ax.set_ylabel('Selection Frequency', color='#475569')
        ax.tick_params(colors='#475569')
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['left'].set_color('#cbd5e1')
        ax.spines['bottom'].set_color('#cbd5e1')
        plt.tight_layout()
        fig.savefig(buf, format='png', dpi=150, transparent=True)
        plt.close(fig)
        buf.seek(0)
        return buf.getvalue()

    # Genre distribution
    if chart_name.endswith('genre_chart.png'):
        df_logs = pd.read_sql_query(
            "SELECT m.genres FROM recommendation_logs l JOIN movies m ON l.movie_title = m.title", conn
        )
        fig, ax = plt.subplots(figsize=(6, 4.2))
        if not df_logs.empty:
            all_genres = []
            for genres_str in df_logs['genres']:
                if genres_str:
                    all_genres.extend([g.strip() for g in genres_str.split(',')])
            if all_genres:
                genre_series = pd.Series(all_genres).value_counts()
                top_genres = genre_series.head(5)
                if len(genre_series) > 5:
                    other_count = genre_series.iloc[5:].sum()
                    top_genres['Others'] = other_count
                genres_labels = top_genres.index.tolist()
                genre_counts = top_genres.values.tolist()
                genres_labels.reverse()
                genre_counts.reverse()
                bars = ax.barh(genres_labels, genre_counts, color='tab:blue', edgecolor='none', height=0.5)
                for bar in bars:
                    width = bar.get_width()
                    ax.annotate(f'{int(width)}', xy=(width, bar.get_y() + bar.get_height() / 2), xytext=(5, 0), textcoords="offset points", ha='left', va='center', fontweight='bold', color='#1e293b')
            else:
                ax.text(0.5, 0.5, 'No genre details available', ha='center', va='center', color='#64748b')
        else:
            ax.text(0.5, 0.5, 'No recommendation data logged yet', ha='center', va='center', color='#64748b')
        ax.set_title('Recommended Movie Genres', fontsize=12, fontweight='bold', pad=15, color='#0f172a')
        ax.set_xlabel('Recommendation Frequency', color='#475569')
        ax.tick_params(colors='#475569')
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['left'].set_color('#cbd5e1')
        ax.spines['bottom'].set_color('#cbd5e1')
        plt.tight_layout()
        fig.savefig(buf, format='png', dpi=150, transparent=True)
        plt.close(fig)
        buf.seek(0)
        return buf.getvalue()

    # Rating distribution
    if chart_name.endswith('rating_dist.png'):
        df_movies = pd.read_sql_query("SELECT vote_average FROM movies", conn)
        fig, ax = plt.subplots(figsize=(6, 4.2))
        if not df_movies.empty:
            ax.hist(df_movies['vote_average'], bins=10, color='tab:blue', edgecolor='white', rwidth=0.85)
            ax.set_xlabel('Movie Rating (0-10)', color='#475569')
            ax.set_ylabel('Number of Movies', color='#475569')
            ax.tick_params(colors='#475569')
        else:
            ax.text(0.5, 0.5, 'No movie ratings data available', ha='center', va='center', color='#64748b')
        ax.set_title('Database Rating Distribution', fontsize=12, fontweight='bold', pad=15, color='#0f172a')
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['left'].set_color('#cbd5e1')
        ax.spines['bottom'].set_color('#cbd5e1')
        plt.tight_layout()
        fig.savefig(buf, format='png', dpi=150, transparent=True)
        plt.close(fig)
        buf.seek(0)
        return buf.getvalue()

    return None

# ----------------- SERVER REQUEST HANDLER -----------------

class MovieMoodRequestHandler(BaseHTTPRequestHandler):
    """Custom request handler serving dashboard endpoints and static assets."""
    
    def log_message(self, format, *args):
        # Clean logging format for standard console prints
        print(f"{self.address_string()} - - [{self.log_date_time_string()}] {format % args}")

    def end_headers(self):
        # CORS Headers - critical for VS Code Live Server cross-origin AJAX fetches
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
        super().end_headers()

    def do_OPTIONS(self):
        # Handle pre-flight CORS requests gracefully
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path
        query = urllib.parse.parse_qs(parsed_url.query)

        # 1. API Endpoint: Get recommendations and log selection
        if path == '/api/recommend':
            mood_list = query.get('mood', [])
            mood = mood_list[0].strip().lower() if mood_list else ''
            
            if not mood or mood not in MOOD_MAP:
                self.send_response(400)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"error": "Invalid or missing mood parameter"}).encode('utf-8'))
                return
                
            conn = sqlite3.connect(DB_PATH)
            df = pd.read_sql_query("SELECT * FROM movies", conn)
            
            target_genres = MOOD_MAP[mood]
            conflict_genres = CONFLICTS.get(mood, [])
            
            def matches_mood(genres_str):
                if pd.isna(genres_str) or not isinstance(genres_str, str) or not genres_str.strip():
                    return False
                genres_list = [g.strip().lower() for g in genres_str.split(',')]
                
                # Check target genres
                if not any(t.lower() in genres_list for t in target_genres):
                    return False
                    
                # Check conflicts
                if any(c.lower() in genres_list for c in conflict_genres):
                    return False
                    
                return True
                
            # Filter matches
            filtered_df = df[df['genres'].apply(matches_mood)]
            
            # Filter by quality threshold (vote_count >= 100)
            filtered_df_threshold = filtered_df[filtered_df['vote_count'] >= 100]
            if len(filtered_df_threshold) >= 10:
                filtered_df = filtered_df_threshold
            # Build a candidate pool and sample recommendations so results vary
            candidate_pool = filtered_df
            # If many high-quality results, narrow to a top slice before sampling
            if len(filtered_df) >= 50:
                candidate_pool = filtered_df.sort_values(by=['vote_average', 'vote_count'], ascending=[False, False]).head(50)
            elif len(filtered_df) >= 10:
                candidate_pool = filtered_df

            # Choose up to 10 recommendations. Use weighted sampling favoring higher-rated and more-voted movies.
            sample_n = min(10, len(candidate_pool))
            if sample_n == 0:
                recommended = candidate_pool.head(0)
            else:
                try:
                    # Weight = vote_average * (vote_count + 1)
                    weights = candidate_pool['vote_average'].fillna(0).astype(float) * (candidate_pool['vote_count'].fillna(0).astype(float) + 1)
                    if weights.sum() <= 0:
                        # fallback to uniform random sample
                        sampled = candidate_pool.sample(n=sample_n, replace=False)
                    else:
                        sampled = candidate_pool.sample(n=sample_n, replace=False, weights=weights)
                    # Sort sampled results for consistent display (by rating then votes)
                    recommended = sampled.sort_values(by=['vote_average', 'vote_count'], ascending=[False, False])
                except Exception:
                    # If sampling fails for any reason, return top results deterministically
                    recommended = candidate_pool.sort_values(by=['vote_average', 'vote_count'], ascending=[False, False]).head(sample_n)
            
            # Log in SQLite
            cursor = conn.cursor()
            for _, movie in recommended.iterrows():
                cursor.execute(
                    "INSERT INTO recommendation_logs (mood, movie_title) VALUES (?, ?)",
                    (mood, movie['title'])
                )
            conn.commit()
            conn.close()
            
            results = recommended.to_dict(orient='records')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"mood": mood, "movies": results}).encode('utf-8'))
            return

        # 2. API Endpoint: Get stats and KPIs for dashboard load
        elif path == '/api/stats':
            # Compute stats and return; charts are served dynamically when requested
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            
            # Total requests
            cursor.execute("SELECT COUNT(*) FROM recommendation_logs")
            total_recs = cursor.fetchone()[0]
            
            # Top mood
            cursor.execute("""
                SELECT mood, COUNT(*) as count 
                FROM recommendation_logs 
                GROUP BY mood 
                ORDER BY count DESC 
                LIMIT 1
            """)
            mood_row = cursor.fetchone()
            most_popular_mood = mood_row[0].capitalize() if mood_row else "None"
            
            # Top movie
            cursor.execute("""
                SELECT movie_title, COUNT(*) as count 
                FROM recommendation_logs 
                GROUP BY movie_title 
                ORDER BY count DESC 
                LIMIT 1
            """)
            movie_row = cursor.fetchone()
            most_recommended_movie = f"{movie_row[0]} ({movie_row[1]} times)" if movie_row else "None"
            
            conn.close()
            
            stats_data = {
                "total_recommendations": total_recs,
                "most_popular_mood": most_popular_mood,
                "most_recommended_movie": most_recommended_movie
            }
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(stats_data).encode('utf-8'))
            return

        # 3. Serving Static Assets and HTML Views
        else:
            # Serve dynamically generated chart images from memory to avoid disk writes
            if path.startswith('/static/charts/') and path.endswith('.png'):
                chart_name = os.path.basename(path)
                conn = sqlite3.connect(DB_PATH)
                try:
                    img_bytes = chart_bytes(chart_name, conn)
                    if img_bytes is None:
                        raise ValueError('Unknown chart')
                    self.send_response(200)
                    self.send_header('Content-Type', 'image/png')
                    self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
                    self.send_header('Pragma', 'no-cache')
                    self.send_header('Expires', '0')
                    self.end_headers()
                    self.wfile.write(img_bytes)
                    return
                except Exception as e:
                    print('Chart generation error:', e)
                    self.send_response(500)
                    self.send_header('Content-Type', 'text/plain')
                    self.end_headers()
                    self.wfile.write(b"500 Internal Server Error")
                    conn.close()
                    return
                finally:
                    conn.close()

            local_path = ''
            content_type = 'text/plain'

            # Serve root HTML documents
            if path == '/' or path == '/index.html':
                local_path = 'index.html'
                content_type = 'text/html; charset=utf-8'
            elif path == '/dashboard' or path == '/dashboard.html':
                local_path = 'dashboard.html'
                content_type = 'text/html; charset=utf-8'
            # Serve assets under static/
            elif path.startswith('/static/'):
                local_path = path.lstrip('/')
                if local_path.endswith('.css'):
                    content_type = 'text/css'
                elif local_path.endswith('.js'):
                    content_type = 'application/javascript'
                elif local_path.endswith('.png'):
                    content_type = 'image/png'

            # Write file bytes if file exists
            if local_path and os.path.exists(local_path) and os.path.isfile(local_path):
                self.send_response(200)
                self.send_header('Content-Type', content_type)
                self.end_headers()
                with open(local_path, 'rb') as f:
                    self.wfile.write(f.read())
            else:
                self.send_response(404)
                self.send_header('Content-Type', 'text/plain')
                self.end_headers()
                self.wfile.write(b"404 Not Found")

def run_server():
    init_db()
    server_address = ('', PORT)
    httpd = HTTPServer(server_address, MovieMoodRequestHandler)
    print(f"Standard HTTP Server running on http://localhost:{PORT} ...")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server...")
        httpd.server_close()

if __name__ == '__main__':
    run_server()
