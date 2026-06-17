document.addEventListener('DOMContentLoaded', () => {
    const moodButtons = document.querySelectorAll('.mood-btn');
    const movieGrid = document.getElementById('movie-grid');
    const loader = document.getElementById('loader');
    const resultsHeader = document.getElementById('results-header');
    const resultsLabel = document.getElementById('results-label');

    // Auto-detect backend API base depending on if served by Live Server (e.g. port 5500) or Flask (port 5000)
    const API_BASE = window.location.port === '5000' ? '' : 'http://127.0.0.1:5000';

    moodButtons.forEach(button => {
        button.addEventListener('click', () => {
            // 1. Manage active CSS class toggle
            moodButtons.forEach(btn => btn.classList.remove('active'));
            button.classList.add('active');

            const mood = button.getAttribute('data-mood');
            
            // 2. Clear current screen elements and show loader
            movieGrid.innerHTML = '';
            resultsHeader.style.display = 'none';
            loader.style.display = 'flex';

            // 3. Perform asynchronous HTTP GET query to Flask backend
            fetch(`${API_BASE}/api/recommend?mood=${encodeURIComponent(mood)}`)
                .then(response => {
                    if (!response.ok) {
                        throw new Error('API server returned an error');
                    }
                    return response.json();
                })
                .then(data => {
                    // Hide loader spinner
                    loader.style.display = 'none';

                    const movies = data.movies || [];
                    if (movies.length > 0) {
                        // Display results header
                        resultsLabel.textContent = `Perfect matches for your "${mood.charAt(0).toUpperCase() + mood.slice(1)}" vibe:`;
                        resultsHeader.style.display = 'block';

                        // Build and inject movie card elements into HTML grid
                        movieGrid.innerHTML = movies.map(movie => {
                            const rating = movie.vote_average ? movie.vote_average.toFixed(1) : '0.0';
                            
                            // Split genre string into HTML tags/badges
                            const genreTags = movie.genres 
                                ? movie.genres.split(',').map(g => `<span class="genre-tag">${g.trim()}</span>`).join(' ') 
                                : '';
                            
                            // Format budget and revenue into readable formats
                            const budgetStr = movie.budget && movie.budget > 0 
                                ? `$${(movie.budget / 1000000).toFixed(1)}M` 
                                : 'N/A';
                            const revenueStr = movie.revenue && movie.revenue > 0 
                                ? `$${(movie.revenue / 1000000).toFixed(1)}M` 
                                : 'N/A';

                            return `
                                <div class="movie-card">
                                    <div class="movie-body">
                                        <div class="movie-title-row">
                                            <h3 class="movie-title">${movie.title}</h3>
                                            <span class="movie-year">${movie.release_year || 'N/A'}</span>
                                        </div>
                                        <div class="movie-meta">
                                            <span class="movie-rating">★ ${rating}/10</span>
                                            <span class="movie-director">Dir: ${movie.director || 'Unknown'}</span>
                                        </div>
                                        <div class="movie-genres">
                                            ${genreTags}
                                        </div>
                                        <p class="movie-plot">${movie.overview || 'No description available.'}</p>
                                        <div class="movie-financials" style="margin-top: 16px; font-size: 0.8rem; color: var(--text-muted); display: flex; gap: 16px;">
                                            <span><strong>Budget:</strong> ${budgetStr}</span>
                                            <span><strong>Revenue:</strong> ${revenueStr}</span>
                                        </div>
                                    </div>
                                </div>
                            `;
                        }).join('');
                    } else {
                        // Display empty state if no movies found
                        movieGrid.innerHTML = `
                            <div class="empty-state">
                                <p class="empty-title">We couldn't find any movie recommendations for this mood in the database.</p>
                            </div>
                        `;
                    }
                })
                .catch(err => {
                    console.error('Error fetching recommendations:', err);
                    loader.style.display = 'none';
                    // Display error state to user
                    movieGrid.innerHTML = `
                        <div class="empty-state">
                            <p class="empty-title">Oops! Something went wrong while loading movie recommendations. Please try again.</p>
                        </div>
                    `;
                });
        });
    });
});
