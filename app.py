import time
import pickle
import streamlit as st
import requests
import pandas as pd

# Replace with your actual TMDB Bearer token API key
TMDB_BEARER_TOKEN = "TMDB_BEARER_TOKEN_FROM_CONFIG"

def fetch_poster(movie_id, retries=3):
    """Fetches movie poster URL from TMDB API with retries and Bearer token auth."""
    if pd.isna(movie_id):
        return "https://placehold.co/500x750/333/FFFFFF?text=No+Poster"

    movie_id = int(movie_id)
    url = f"https://api.themoviedb.org/3/movie/{movie_id}"
    headers = {
        "accept": "application/json",
        "Authorization": f"Bearer {TMDB_BEARER_TOKEN}"
    }

    for attempt in range(retries):
        try:
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            data = response.json()

            # Handle movie not found
            if 'status_code' in data and data['status_code'] == 34:
                return "https://placehold.co/500x750/333/FFFFFF?text=Movie+Not+Found"

            poster_path = data.get('poster_path')
            if poster_path:
                return f"https://image.tmdb.org/t/p/w500{poster_path}"
            else:
                return "https://placehold.co/500x750/333/FFFFFF?text=No+Poster+Available"

        except requests.exceptions.RequestException as e:
            if attempt < retries - 1:
                time.sleep(2 ** attempt)  # Exponential backoff
            else:
                st.warning(f"Failed to fetch poster for movie ID {movie_id}: {e}")
    return "https://placehold.co/500x750/333/FFFFFF?text=Unable+to+Load"

def recommend(movie):
    try:
        index = movies[movies['title'] == movie].index[0]
    except IndexError:
        st.error("Movie not found in the dataset. Please select another one.")
        return [], [], [], []

    distances = sorted(list(enumerate(similarity[index])), reverse=True, key=lambda x: x[1])

    recommended_movie_names = []
    recommended_movie_posters = []
    recommended_movie_years = []
    recommended_movie_ratings = []

    for i, distance in enumerate(distances[1:6]):
        movie_id = movies.iloc[distance[0]]['movie_id']
        
        if i != 0:
            time.sleep(0.5)  # Delay between API calls to prevent throttling
            
        recommended_movie_posters.append(fetch_poster(movie_id))
        recommended_movie_names.append(movies.iloc[distance[0]]['title'])
        recommended_movie_years.append(movies.iloc[distance[0]]['year'])
        recommended_movie_ratings.append(movies.iloc[distance[0]]['vote_average'])

    return recommended_movie_names, recommended_movie_posters, recommended_movie_years, recommended_movie_ratings

st.set_page_config(layout="wide")
st.header('Movie Recommender System Using Machine Learning')

try:
    movies = pickle.load(open('artifacts/movie_dict.pkl', 'rb'))
    similarity = pickle.load(open('artifacts/similarity.pkl', 'rb'))
except FileNotFoundError:
    st.error("Model files not found. Please run the data processing notebook first.")
    st.stop()

movie_list = movies['title'].values
selected_movie = st.selectbox("Type or select a movie from the dropdown", movie_list)

if st.button('Show Recommendation'):
    with st.spinner('Finding recommendations...'):
        recommended_names, recommended_posters, recommended_years, recommended_ratings = recommend(selected_movie)

    if recommended_names:
        cols = st.columns(5)
        for i, col in enumerate(cols):
            with col:
                st.text(recommended_names[i])
                st.image(recommended_posters[i])
                year = recommended_years[i]
                st.caption(f"Year: {int(year)}" if pd.notna(year) else "Year: N/A")
                st.caption(f"Rating: {recommended_ratings[i]:.1f} ⭐")
