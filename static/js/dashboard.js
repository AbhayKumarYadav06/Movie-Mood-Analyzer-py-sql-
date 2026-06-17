document.addEventListener('DOMContentLoaded', () => {
    // Auto-detect backend API base depending on if served by Live Server (e.g. port 5500) or Flask (port 5000)
    const API_BASE = window.location.port === '5000' ? '' : 'http://127.0.0.1:5000';
    
    const totalRecsEl = document.getElementById('total-recs');
    const popularMoodEl = document.getElementById('popular-mood');
    const topMovieEl = document.getElementById('top-movie');
    const chartsContainer = document.getElementById('charts-container');
    const emptyState = document.getElementById('empty-state');
    
    // Elements for chart image sources
    const moodChartImg = document.getElementById('mood-chart-img');
    const genreChartImg = document.getElementById('genre-chart-img');
    const ratingChartImg = document.getElementById('rating-chart-img');

    // Fetch dashboard SQL aggregates via AJAX
    fetch(`${API_BASE}/api/stats`)
        .then(res => {
            if (!res.ok) {
                throw new Error('API server returned an error');
            }
            return res.json();
        })
        .then(data => {
            totalRecsEl.textContent = data.total_recommendations;
            popularMoodEl.textContent = data.most_popular_mood;
            topMovieEl.textContent = data.most_recommended_movie;

            if (data.total_recommendations > 0) {
                // Set images with cache-buster parameter (v) to prevent browser cache issues
                const v = data.total_recommendations;
                moodChartImg.src = `${API_BASE}/static/charts/mood_chart.png?v=${v}`;
                genreChartImg.src = `${API_BASE}/static/charts/genre_chart.png?v=${v}`;
                ratingChartImg.src = `${API_BASE}/static/charts/rating_dist.png?v=${v}`;
                
                chartsContainer.style.display = 'grid';
                emptyState.style.display = 'none';
            } else {
                chartsContainer.style.display = 'none';
                emptyState.style.display = 'block';
            }
        })
        .catch(err => {
            console.error('Error fetching statistics:', err);
            totalRecsEl.textContent = 'Error';
            popularMoodEl.textContent = 'Error';
            topMovieEl.textContent = 'Error';
            chartsContainer.style.display = 'none';
            emptyState.style.display = 'block';
        });
});
