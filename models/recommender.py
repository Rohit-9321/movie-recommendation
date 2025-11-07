import pandas as pd
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from typing import Tuple, List, Dict


def build_user_item_matrix(ratings_df: pd.DataFrame) -> pd.DataFrame:
    """Convert ratings DataFrame to user-item matrix with users as rows and movies as columns."""
    R = ratings_df.pivot_table(index='userId', columns='movieId', values='rating').fillna(0)
    return R


def train_recommender(ratings_df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Train a very simple user-based collaborative filtering model.

    Returns user-item matrix R and user-user similarity DataFrame.
    """
    R = build_user_item_matrix(ratings_df)
    user_ids = R.index
    if len(user_ids) == 0 or R.shape[1] == 0:
        return R, pd.DataFrame()
    sim = cosine_similarity(R)
    np.fill_diagonal(sim, 0)
    sim_df = pd.DataFrame(sim, index=user_ids, columns=user_ids)
    return R, sim_df


def recommend_for_user(user_id: int, R: pd.DataFrame, sim_df: pd.DataFrame, movies_df: pd.DataFrame, top_n: int = 5) -> List[Dict]:
    """Recommend top_n movies for user_id.

    Strategy: predict ratings for unrated movies using a weighted sum of other users' ratings
    weighted by user-user similarity.
    """
    if user_id not in R.index:
        return []

    user_ratings = R.loc[user_id]
    unrated = user_ratings[user_ratings == 0].index
    if len(unrated) == 0:
        return []

    sims = sim_df.loc[user_id]
    denom = sims.abs().sum() + 1e-9

    preds = {}
    for movie in unrated:
        # weighted sum of ratings for this movie across other users
        numer = (sims * R[movie]).sum()
        preds[movie] = numer / denom

    # sort predictions
    pred_series = pd.Series(preds).sort_values(ascending=False).head(top_n)
    recommended = movies_df[movies_df['movieId'].isin(pred_series.index)].copy()
    # preserve recommendation score
    recommended['predicted_score'] = recommended['movieId'].map(pred_series)
    # return as list of dicts
    return recommended.sort_values('predicted_score', ascending=False).to_dict('records')


if __name__ == '__main__':
    print("Recommender module loaded")
