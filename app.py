import streamlit as st
import pandas as pd
import subprocess
import sys
import os
import time
from datetime import datetime
from db.mongo_connection import get_collection, get_db, client, MONGO_URI, DB_NAME
from models.recommender import train_recommender, recommend_for_user
from analytics.stream_analysis import top_n_by_avg_rating, most_active_users, rating_counts_over_time

st.set_page_config(page_title="Movie Recommendation Dashboard", layout='wide')

st.title("Movie Recommendation & Streaming Analytics Demo")

# Sidebar controls
st.sidebar.header("Controls")

AUTO_REFRESH_DEFAULT = False


@st.cache_data(ttl=10)
def load_data():
    movies = pd.DataFrame(list(get_collection('movies').find({}, {'_id': 0})))
    users = pd.DataFrame(list(get_collection('users').find({}, {'_id': 0})))
    ratings = pd.DataFrame(list(get_collection('ratings').find({}, {'_id': 0})))
    return movies, users, ratings


def start_simulator_process(pause_seconds: float = 3.0):
    """Start the stream simulator as a background process and store handle in session state."""
    if st.session_state.get('sim_proc') is not None:
        st.warning('Simulator already running')
        return
    script_path = os.path.join(os.getcwd(), 'stream', 'stream_simulator.py')
    cmd = [sys.executable, script_path, '--pause', str(pause_seconds)]
    # start detached process
    proc = subprocess.Popen(cmd)
    st.session_state['sim_proc'] = proc
    st.success(f'Started simulator (pid={proc.pid})')


def stop_simulator_process():
    proc = st.session_state.get('sim_proc')
    if proc is None:
        st.info('No simulator process found')
        return
    try:
        proc.terminate()
        st.session_state['sim_proc'] = None
        st.success('Stopped simulator')
    except Exception as e:
        st.error(f'Error stopping simulator: {e}')


def main():
    # Auto-refresh controls
    auto_refresh = st.sidebar.checkbox('Auto refresh', value=AUTO_REFRESH_DEFAULT)
    interval = st.sidebar.slider('Refresh interval (seconds)', 1, 30, 5)

    # Simulator controls
    st.sidebar.markdown('### Stream simulator')
    pause = st.sidebar.number_input('Simulator pause (s)', min_value=0.1, value=3.0)
    col1, col2 = st.sidebar.columns(2)
    if col1.button('Start simulator'):
        start_simulator_process(pause)
    if col2.button('Stop simulator'):
        stop_simulator_process()

    movies_df, users_df, ratings_df = load_data()

    # Manual refresh control: allow users to clear cached data and refresh explicitly.
    if st.sidebar.button("Clear cache / Refresh data"):
        try:
            st.cache_data.clear()
        except Exception:
            pass
        if hasattr(st, 'experimental_rerun'):
            try:
                st.experimental_rerun()
            except Exception:
                st.info("Cache cleared — please refresh the browser to reload data.")
        else:
            st.info("Cache cleared — please refresh the browser to reload data.")

    # Auto-refresh action (inject HTML meta refresh so browser reloads)
    if auto_refresh:
        # Use a meta refresh tag so the browser reloads the page every `interval` seconds.
        # Avoids relying on Streamlit experimental APIs that may not be available.
        st.markdown(f"<meta http-equiv=\"refresh\" content=\"{interval}\">", unsafe_allow_html=True)

    # Layout
    left, right = st.columns([1, 2])
    with left:
        st.header("User Recommendations")
        # show users as "id - name" for clarity in the UI
        if not users_df.empty and 'userId' in users_df.columns and 'name' in users_df.columns:
            user_options = users_df.apply(lambda r: f"{int(r['userId'])} - {r['name']}", axis=1).tolist()
        elif not users_df.empty and 'userId' in users_df.columns:
            user_options = users_df['userId'].tolist()
        else:
            user_options = []

        if user_options:
            user_select = st.selectbox("Select user:", options=user_options)
        else:
            user_select = None
        top_n = st.slider("Number of recommendations", 1, 10, 5)
        # Recommendation action
        if st.button("Get Recommendations"):
            if ratings_df.empty:
                st.info("No ratings in database. Use data loader to populate sample ratings.")
            else:
                # parse selected user id when displayed as "id - name"
                try:
                    if isinstance(user_select, str) and ' - ' in str(user_select):
                        sel_user_id = int(str(user_select).split(' - ')[0])
                    else:
                        sel_user_id = int(user_select) if user_select is not None else None
                except Exception:
                    sel_user_id = None

                R, sim = train_recommender(ratings_df)
                recs = recommend_for_user(sel_user_id, R, sim, movies_df, top_n=top_n)
                if not recs:
                    st.info("No recommendations available for this user (maybe they rated everything or are unknown).")
                else:
                    rec_df = pd.DataFrame(recs)
                    st.table(rec_df[['movieId', 'title', 'genre', 'predicted_score']])

        # --- Add rating form (allows users to submit a rating from the UI) ---
        st.markdown('---')
        st.subheader('Submit a Rating')
        with st.form(key='rating_form'):
            # display choices as "id - title" and "id - name" for clarity
            movie_opts = movies_df.apply(lambda r: f"{int(r['movieId'])} - {r.get('title', '')}", axis=1).tolist() if not movies_df.empty else []
            user_opts = users_df.apply(lambda r: f"{int(r['userId'])} - {r.get('name', '')}", axis=1).tolist() if not users_df.empty else []
            movie_choice = st.selectbox('Movie', options=movie_opts)
            user_choice = st.selectbox('User', options=user_opts)
            score = st.slider('Rating', min_value=1.0, max_value=5.0, value=4.0, step=0.5)
            submitted = st.form_submit_button('Submit Rating')
            if submitted:
                try:
                    m_id = int(str(movie_choice).split(' - ')[0])
                    u_id = int(str(user_choice).split(' - ')[0])
                    doc = {'userId': u_id, 'movieId': m_id, 'rating': float(score), 'timestamp': datetime.utcnow()}
                    get_collection('ratings').insert_one(doc)
                    st.success('Rating submitted')
                    try:
                        st.cache_data.clear()
                    except Exception:
                        pass
                except Exception as e:
                    st.error(f'Error submitting rating: {e}')

        # --- Create user form ---
        st.subheader('Create new user')
        with st.form(key='create_user_form'):
            suggested_id = int(users_df['userId'].max()) + 1 if (not users_df.empty and 'userId' in users_df.columns) else 1
            new_name = st.text_input('Name')
            new_id = st.number_input('User ID', min_value=1, value=suggested_id)
            create_sub = st.form_submit_button('Create User')
            if create_sub:
                if not new_name:
                    st.error('Please enter a name')
                else:
                    try:
                        get_collection('users').insert_one({'userId': int(new_id), 'name': new_name})
                        st.success(f'Created user {new_name} (id={new_id})')
                        try:
                            st.cache_data.clear()
                        except Exception:
                            pass
                    except Exception as e:
                        st.error(f'Error creating user: {e}')

    with right:
        st.header("Streaming Analytics")
        st.subheader("Top 5 Movies (All time)")
        top_all = top_n_by_avg_rating(5)
        # map movieId -> title for nicer display
        if top_all:
            top_all_df = pd.DataFrame(top_all)
            # `_id` contains movieId in aggregation results
            top_all_df['movieId'] = top_all_df['_id']
            if not movies_df.empty and 'movieId' in movies_df.columns and 'title' in movies_df.columns:
                title_map = movies_df.set_index('movieId')['title'].to_dict()
                top_all_df['title'] = top_all_df['movieId'].map(title_map)
            st.dataframe(top_all_df[['title', 'avgRating', 'count']])
        else:
            st.info('No movie ratings available (all time).')

        st.subheader("Top 5 Movies (Last 10 minutes)")
        top_recent = top_n_by_avg_rating(5, minutes=10)
        if top_recent:
            top_recent_df = pd.DataFrame(top_recent)
            top_recent_df['movieId'] = top_recent_df['_id']
            if not movies_df.empty and 'movieId' in movies_df.columns and 'title' in movies_df.columns:
                title_map = movies_df.set_index('movieId')['title'].to_dict()
                top_recent_df['title'] = top_recent_df['movieId'].map(title_map)
            st.dataframe(top_recent_df[['title', 'avgRating', 'count']])
        else:
            st.info('No recent movie ratings in the selected window.')

        st.subheader("Most Active Users (Last 10 minutes)")
        active = most_active_users(10, 5)
        if active:
            active_df = pd.DataFrame(active)
            active_df['userId'] = active_df['_id']
            if not users_df.empty and 'userId' in users_df.columns and 'name' in users_df.columns:
                user_map = users_df.set_index('userId')['name'].to_dict()
                active_df['user_name'] = active_df['userId'].map(user_map)
            st.dataframe(active_df[['user_name', 'count']])
        else:
            st.info('No active users in the selected window.')

        st.subheader("Rating counts over time (last 10 mins)")
        counts = rating_counts_over_time(window_minutes=10, interval_seconds=30)
        if not counts.empty:
            st.line_chart(counts)
        else:
            st.info("No rating events in the selected window.")

        st.subheader("Latest Ratings (live)")
        # control for how many recent events to show
        latest_n = st.number_input('Show latest N ratings', min_value=1, max_value=200, value=10)
        try:
            raw_docs = list(get_collection('ratings').find({}, {'_id': 0}).sort('timestamp', -1).limit(int(latest_n)))
        except Exception:
            raw_docs = []

        if raw_docs:
            latest_df = pd.DataFrame(raw_docs)
            # ensure timestamp is parsed
            if 'timestamp' in latest_df.columns:
                latest_df['timestamp'] = pd.to_datetime(latest_df['timestamp'])
            # map ids to names/titles
            if not users_df.empty and 'userId' in users_df.columns and 'name' in users_df.columns:
                user_map = users_df.set_index('userId')['name'].to_dict()
                latest_df['user_name'] = latest_df['userId'].map(user_map)
            if not movies_df.empty and 'movieId' in movies_df.columns and 'title' in movies_df.columns:
                movie_map = movies_df.set_index('movieId')['title'].to_dict()
                latest_df['movie_title'] = latest_df['movieId'].map(movie_map)

            display_cols = ['timestamp', 'user_name', 'movie_title', 'rating']
            # fallback to ids if names/titles missing
            if 'user_name' not in latest_df.columns:
                display_cols[1] = 'userId'
            if 'movie_title' not in latest_df.columns:
                display_cols[2] = 'movieId'

            st.dataframe(latest_df[display_cols])
        else:
            st.info('No recent rating events found.')

    st.markdown("---")
    st.write("Run the stream simulator in a separate terminal to insert live ratings and refresh this page to see updates.")
    st.write("Examples:")
    st.code("python data_loader.py")
    st.code("python .\\stream\\stream_simulator.py --pause 3")

    st.sidebar.markdown("---")
    st.sidebar.markdown("### Data preview (quick)")
    # Debug panel to show which MongoDB the app is connected to (helps diagnose multiple clusters)
    with st.sidebar.expander("Connection debug", expanded=False):
        try:
            # Mask credentials for display
            masked = MONGO_URI
            try:
                import re
                masked = re.sub(r'mongodb\+srv://[^:]+:[^@]+@', 'mongodb+srv://***:***@', MONGO_URI)
            except Exception:
                pass
            db = get_db()
            st.write(f"DB name: {db.name}")
            st.write(f"URI: {masked}")
            names = db.list_collection_names()
            for c in ['movies', 'users', 'ratings']:
                if c in names:
                    st.write(f"{c}: {db[c].count_documents({})}")
                else:
                    st.write(f"{c}: (missing)")
        except Exception as e:
            st.write("Debug error:", e)
    # Allow the user to control how many preview rows to show
    preview_rows = st.sidebar.number_input('Preview rows', min_value=1, max_value=200, value=10)
    show_all_movies = st.sidebar.checkbox('Show all movies (be careful)', value=False)
    if not movies_df.empty:
        st.sidebar.write(f"Movies: {len(movies_df)}")
        if show_all_movies:
            st.sidebar.dataframe(movies_df)
        else:
            st.sidebar.dataframe(movies_df.head(preview_rows))
    else:
        st.sidebar.info("No movies found. Run data_loader.py to populate sample data.")

    if not users_df.empty:
        st.sidebar.write(f"Users: {len(users_df)}")
        st.sidebar.dataframe(users_df.head(preview_rows))
    else:
        st.sidebar.info("No users found. Run data_loader.py to populate sample data.")

    if not ratings_df.empty:
        st.sidebar.write(f"Ratings: {len(ratings_df)}")
    else:
        st.sidebar.info("No ratings found. Start the stream simulator to insert events.")


if __name__ == '__main__':
    main()
