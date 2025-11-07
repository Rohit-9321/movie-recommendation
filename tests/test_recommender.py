import pandas as pd
from models.recommender import build_user_item_matrix, train_recommender, recommend_for_user


def sample_ratings():
    data = [
        {'userId': 1, 'movieId': 10, 'rating': 5.0},
        {'userId': 1, 'movieId': 11, 'rating': 4.0},
        {'userId': 2, 'movieId': 10, 'rating': 5.0},
        {'userId': 2, 'movieId': 12, 'rating': 4.5},
        {'userId': 3, 'movieId': 11, 'rating': 4.5},
    ]
    return pd.DataFrame(data)


def sample_movies():
    return pd.DataFrame([
        {'movieId': 10, 'title': 'Movie A', 'genre': ['Drama']},
        {'movieId': 11, 'title': 'Movie B', 'genre': ['Action']},
        {'movieId': 12, 'title': 'Movie C', 'genre': ['Comedy']},
    ])


def test_build_matrix_and_similarity():
    ratings = sample_ratings()
    R = build_user_item_matrix(ratings)
    assert 1 in R.index
    assert 10 in R.columns


def test_recommend_for_user():
    ratings = sample_ratings()
    movies = sample_movies()
    R, sim = train_recommender(ratings)
    recs = recommend_for_user(3, R, sim, movies, top_n=2)
    # user 3 has rated movie 11; expect recommendations possibly include movie 10 or 12
    assert isinstance(recs, list)
    # recommended items should have predicted_score
    if recs:
        assert 'predicted_score' in recs[0]
