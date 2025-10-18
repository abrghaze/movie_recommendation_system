import streamlit as st
import pickle
import requests
import streamlit.components.v1 as components

# Page configuration
st.set_page_config(page_title="Movie Recommender", page_icon="🎬", layout="wide")

# Cache the poster fetching to avoid repeated API calls
@st.cache_data(ttl=3600)
def fetch_poster(movie_id):
    """Fetch movie poster from TMDB API with error handling"""
    try:
        url = f"https://api.themoviedb.org/3/movie/{movie_id}?api_key=c7ec19ffdd3279641fb606d19ceb9bb1&language=en-US"
        response = requests.get(url, timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            
            if 'poster_path' in data and data['poster_path']:
                poster_path = data['poster_path']
                full_path = f"https://image.tmdb.org/t/p/w500{poster_path}"
                return full_path, data.get('title', 'Unknown')
            else:
                return "https://via.placeholder.com/500x750?text=No+Poster", "Unknown"
        else:
            return "https://via.placeholder.com/500x750?text=Movie+Not+Found", "Unknown"
            
    except requests.exceptions.Timeout:
        return "https://via.placeholder.com/500x750?text=Timeout", "Unknown"
    except Exception as e:
        return "https://via.placeholder.com/500x750?text=Error", "Unknown"


# Load data with error handling
@st.cache_resource
def load_data():
    """Load movie data and similarity matrix"""
    try:
        movies = pickle.load(open("data_processed/movies_list.pkl", 'rb'))
        similarity = pickle.load(open("data_processed/similarity.pkl", 'rb'))
        return movies, similarity
    except FileNotFoundError as e:
        st.error(f"Data files not found: {str(e)}")
        st.stop()
    except Exception as e:
        st.error(f"Error loading data: {str(e)}")
        st.stop()


movies, similarity = load_data()
movies_list = movies['title'].values

# Centered Header
st.markdown("""
    <h1 style='text-align: center;'>🎬 Movie Recommendation System</h1>
""", unsafe_allow_html=True)

st.markdown("---")

# Initialize session state for selected movie
if 'selected_movie' not in st.session_state:
    st.session_state.selected_movie = movies_list[0]

# Carousel title
st.markdown("""
    <h3 style='text-align: left; margin-bottom: 20px;'>Today's Movies Recommendation:</h3>
""", unsafe_allow_html=True)

# Image carousel component
imageCarouselComponent = components.declare_component("image-carousel-component", path="frontend/public")

# Movie IDs and titles for carousel
carousel_movies = [
    (1632, "Mississippi Burning"),
    (299536, "Avengers: Infinity War"),
    (17455, "Hellraiser"),
    (2830, "My Boss's Daughter"),
    (429422, "Capone"),
    (9722, "Bewitched"),
    (13972, "The Women"),
    (240, "The Godfather"),
    (155, "The Dark Knight"),
    (598, "City of God"),
    (914, "The Great Dictator"),
    (255709, "Hope"),
    (572154, "Watchmen")
]

# Build image URLs and create mapping
imageUrls = []
url_to_title = {}

for movie_id, fallback_title in carousel_movies:
    poster_url, api_title = fetch_poster(movie_id)
    imageUrls.append(poster_url)
    
    # Try to match with database
    matching_movies = movies[movies['title'].str.contains(
        api_title if api_title != "Unknown" else fallback_title, 
        case=False, 
        na=False
    )]
    
    if not matching_movies.empty:
        actual_title = matching_movies.iloc[0]['title']
        url_to_title[poster_url] = actual_title

# Render carousel and get clicked image URL
clicked_image_url = imageCarouselComponent(imageUrls=imageUrls, height=200)

# If user clicked on a poster in the carousel
if clicked_image_url and clicked_image_url in url_to_title:
    st.session_state.selected_movie = url_to_title[clicked_image_url]

st.markdown("---")

# Movie selection
st.subheader("Select a movie to see its similars:")
select_values = st.selectbox(
    'Choose a movie',
    movies_list,
    index=list(movies_list).index(st.session_state.selected_movie) if st.session_state.selected_movie in movies_list else 0,
    label_visibility="collapsed"
)

# Update session state when selectbox changes
if select_values != st.session_state.selected_movie:
    st.session_state.selected_movie = select_values


def recommend(movie):
    """Generate movie recommendations based on similarity"""
    try:
        # Find movie index
        index = movies[movies['title'] == movie].index[0]
        
        # Calculate distances and sort
        distance = sorted(
            list(enumerate(similarity[index])), 
            reverse=True, 
            key=lambda vector: vector[1]
        )
        
        recommended_movies = []
        recommended_posters = []
        
        # Get top 5 recommendations (excluding the movie itself)
        for i in distance[1:6]:
            try:
                movie_id = movies.iloc[i[0]]['id']
                movie_title = movies.iloc[i[0]]['title']
                
                recommended_movies.append(movie_title)
                poster_url, _ = fetch_poster(movie_id)
                recommended_posters.append(poster_url)
            except KeyError:
                st.warning(f"Movie ID column not found. Check your data structure.")
                continue
        
        return recommended_movies, recommended_posters
    
    except IndexError:
        st.error("Movie not found in database")
        return [], []
    except Exception as e:
        st.error(f"Error generating recommendations: {str(e)}")
        return [], []


# Recommendation button
if st.button('🎯 Show Recommendations', type="primary", use_container_width=True):
    with st.spinner('Finding similar movies...'):
        movie_names, movie_posters = recommend(st.session_state.selected_movie)
        
        if movie_names and movie_posters:
            st.success(f"Top 5 movies similar to **{st.session_state.selected_movie}**:")
            st.markdown("---")
            
            # Display recommendations in columns
            cols = st.columns(5)
            
            for idx, col in enumerate(cols):
                if idx < len(movie_names):
                    with col:
                        st.markdown(f"**{movie_names[idx]}**")
                        st.image(movie_posters[idx], use_container_width=True)
        else:
            st.error("Could not generate recommendations. Please try another movie.")

# Footer
st.markdown("---")
st.markdown(
    "<div style='text-align: center; color: gray;'>Powered by TMDB API</div>",
    unsafe_allow_html=True
)