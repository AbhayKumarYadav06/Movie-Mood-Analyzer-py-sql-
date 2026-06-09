import requests
import pandas as pd
import numpy as np
import sqlite3
import matplotlib.pyplot as plt

# PHASE 2: DATA GATHERING 

# api key = "https://www.omdbapi.com/?t=Superbad&apikey=c03f5cda"
API_KEY = "c03f5cda"  
BASE_URL = "http://www.omdbapi.com/"

# 2. Movies ki list jinka data hume chahiye
movie_titles = [
    "Inside Out", "The Dark Knight", "Amelie", "The Conjuring", 
    "Superbad", "Schindler's List", "Interstellar", "Die Hard", 
    "Eternal Sunshine of the Spotless Mind", "A Quiet Place","Avatar", "Joker", "The Hangover"
]

raw_movie_storage = []
print("Starting data extraction from OMDb...\n")

for title in movie_titles:
    query_parameters = {
        'apikey': API_KEY,
        't': title,      
        'plot': 'full'   
    }
    
    response = requests.get(BASE_URL, params=query_parameters)
    
    if response.status_code == 200:
        data = response.json()
        if data.get('Response') == 'True':
            raw_movie_storage.append(data)
            print(f"Successfully fetched: {title}")
        else:
            print(f"Could not find movie: {title}. Error: {data.get('Error')}")
    else:
        print(f"Network error on {title}. Status: {response.status_code}")

print(f"\nExtraction complete! Collected {len(raw_movie_storage)} movies.")


# PHASE 3: DATA CLEANING & MOOD MAPPING
# Safety Check: Code tabhi aage badhega jab data kam se kam 1 movie ka mila ho
if len(raw_movie_storage) > 0:
    
    df_raw = pd.DataFrame(raw_movie_storage)
    essential_columns = ['Title', 'Year', 'Genre', 'Plot', 'imdbRating', 'Metascore', 'Runtime']
    df_movies = df_raw[essential_columns].copy() 

    # Ratings conversion
    df_movies['imdbRating'] = pd.to_numeric(df_movies['imdbRating'], errors='coerce')
    df_movies['Metascore'] = pd.to_numeric(df_movies['Metascore'], errors='coerce')
    
    # Advanced Conditions checking BOTH Genre and Plot keywords
    conditions = [
        # 1. Joyful: Comedy/Animation genre YA plot mein funny/hilarious words ho
        df_movies['Genre'].str.contains('Comedy|Animation', case=False, na=False) | 
        df_movies['Plot'].str.contains('funny|hilarious|laugh|joke|fun', case=False, na=False),
        
        # 2. Dark: Horror/Thriller genre YA plot mein murder/ghost/terror words ho
        df_movies['Genre'].str.contains('Horror|Thriller|Mystery', case=False, na=False) | 
        df_movies['Plot'].str.contains('murder|kill|ghost|terror|dark|creepy|alien', case=False, na=False),
        
        # 3. Tearjerker: Drama/Romance genre YA plot mein sad/tragic/love words ho
        df_movies['Genre'].str.contains('Drama|Romance', case=False, na=False) | 
        df_movies['Plot'].str.contains('sad|tragic|love|heartbreak|tears|emotional', case=False, na=False),
        
        # 4. Action-Packed: Action/Adventure YA plot mein war/fight/save words ho
        df_movies['Genre'].str.contains('Action|Adventure', case=False, na=False) | 
        df_movies['Plot'].str.contains('war|fight|save|battle|explosion|spy', case=False, na=False)
    ]
    
    mood_choices = [
        'Joyful / Lighthearted', 
        'Dark / Suspenseful', 
        'Tearjerker / Melancholic', 
        'Action-Packed / High-Energy'
    ]
    
    # Naya hybrid Mood column
    df_movies['Mood'] = np.select(conditions, mood_choices, default='Thoughtful / Neutral')
    
    print("\n🎉 Phase 3 Complete! Movies successfully tagged with Moods:")
    print(df_movies[['Title', 'Genre', 'Mood', 'imdbRating']])


    print("Storing data into SQL Database...")
    
    # 1. Local Database se connect karna (agar file nahi hai, toh yeh khud bana dega)
    conn = sqlite3.connect('movie_moods.db')
    
    # 2. Pandas DataFrame ko directly SQL table mein convert karna
    # 'if_exists="replace"' ka matlab hai ki har baar run karne par naya fresh data load hoga
    df_movies.to_sql('movies_table', conn, if_exists='replace', index=False)
    print("💾 Data successfully saved to 'movie_moods.db' inside table 'movies_table'!")
    
    # 3. Ek test SQL Query run karke dekhte hain
    # Chalo sirf 'Dark / Suspenseful' moods waali high-rated movies nikalte hain
    query = """
    SELECT Title, Genre, imdbRating 
    FROM movies_table 
    WHERE Mood = 'Dark / Suspenseful' AND imdbRating > 7.5
    ORDER BY imdbRating DESC
    """
    
    # SQL query ka result direct Pandas DataFrame mein load karna
    sql_result_df = pd.read_sql(query, conn)
    
    print("\n🔍 Testing SQL Query (Top Dark/Suspenseful Movies):")
    print(sql_result_df)

    print("------------------------------------------")
    print("🤖 MOOD RECOMMENDATION SYSTEM READY!")
    print("------------------------------------------")
    
    # Moods ka ek menu bana dete hain taaki user sahi spelling type kare
    print("Available Moods:")
    print("1. Joyful / Lighthearted")
    print("2. Dark / Suspenseful")
    print("3. Tearjerker / Melancholic")
    print("4. Action-Packed / High-Energy")
    print("5. Thoughtful / Neutral")
    
    user_input = input("\n👉 Aapka aaj ka mood kya hai? (Mood ka poora naam type karein ya 'exit' likhein): ").strip()
    
    if user_input.lower() != 'exit':
        # SQL Query jo user ke pasandeda mood ki top-rated movies nikalegi
        recommendation_query = f"""
        SELECT Title, imdbRating, Plot 
        FROM movies_table 
        WHERE Mood LIKE '%{user_input}%'
        ORDER BY imdbRating DESC
        LIMIT 3;
        """
        
        rec_df = pd.read_sql(recommendation_query, conn)
        
        if not rec_df.empty:
            print(f"\n🍿 Here are your top movie recommendations for '{user_input}':\n")
            for index, row in rec_df.iterrows():
                print(f"🎬 {row['Title']} (IMDb: {row['imdbRating']})")
                print(f"📖 Plot: {row['Plot'][:150]}...\n") # Plot ki sirf pehli 150 characters dikhayega
        else:
            print("\n😅 Oops! Is mood ki koi movie abhi database mein nahi hai. Apni movie list badi kijiye!")
    
    # Connection close karna zaroori hai
    conn.close()


    # PHASE 5: MATPLOTLIB VISUALIZATION
    print("\n------------------------------------------")
    print("Generating Mood Distribution Chart...")
    
    mood_counts = df_movies['Mood'].value_counts()       #Database se Moods ka count nikalna
    
    # Chart ka size aur figure set karna
    plt.figure(figsize=(10, 6))
    # Bar chart plot karna (custom cool colors ke sath)
    colors = ['#FF6B6B', '#4D96FF', '#6BCB77', '#FFD93D', '#9B5DE5']
    mood_counts.plot(kind='bar', color=colors[:len(mood_counts)], edgecolor='black')
    # Chart ko sundar banane ke liye Title aur Labels lagana
    plt.title('Movie Mood Analyzer - Dataset Distribution', fontsize=16, fontweight='bold', pad=15)
    plt.xlabel('Detected Mood Categories', fontsize=12, fontweight='bold', labelpad=10)
    plt.ylabel('Number of Movies', fontsize=12, fontweight='bold', labelpad=10)
    # X-axis ke labels ko thoda ghuma dena taaki text overlap na ho
    plt.xticks(rotation=30, ha='right', fontsize=10)
    plt.grid(axis='y', linestyle='--', alpha=0.7) 
    plt.tight_layout()
    print("📊 Opening visualization window...")
    plt.show()
    
else:
    print("\n❌ Error: No data was collected. Please check your API_KEY or internet connection.")


