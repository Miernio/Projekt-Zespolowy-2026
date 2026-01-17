import pandas as pd
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
import os

DATA_DIR = 'data'
BOOKS_FILE   = os.path.join(DATA_DIR, 'books.csv')
RATINGS_FILE = os.path.join(DATA_DIR, 'ratings.csv')


def get_recommendations(user_id, n=8):
    if not os.path.exists(RATINGS_FILE) or os.path.getsize(RATINGS_FILE) == 0:
        return []

    ratings = pd.read_csv(RATINGS_FILE)
    books   = pd.read_csv(BOOKS_FILE)

    matrix = ratings.pivot_table(
        index='user_id',
        columns='book_id',
        values='rating',
        fill_value=0
    )

    popular = ratings.groupby('book_id')['rating'].count().sort_values(ascending=False)

    if user_id not in matrix.index or matrix.loc[user_id].sum() < 3:
        top_ids = popular.head(n).index.tolist()

    else:
        sim = cosine_similarity(matrix)
        sim_scores = sim[matrix.index.get_loc(user_id)]
        similar_idx = np.argsort(sim_scores)[::-1][1:6] 
        similar_users = matrix.index[similar_idx]

        my_rated = matrix.loc[user_id] > 0
        candidates = matrix.loc[similar_users].mean(axis=0)
        candidates = candidates[~my_rated].sort_values(ascending=False)

        top_ids = candidates.head(n).index.tolist()

        if len(top_ids) < n:
            extra = popular.index[~popular.index.isin(top_ids)][:n - len(top_ids)]
            top_ids.extend(extra)


    recommended_books = books[books['book_id'].isin(top_ids)]
    result = []

    for _, row in recommended_books.iterrows():
        user_rating = ratings[(ratings['user_id'] == user_id) & 
                              (ratings['book_id'] == row['book_id'])]['rating']
        user_rating = float(user_rating.iloc[0]) if not user_rating.empty else None

        result.append({
            "book_id": row['book_id'],
            "title": row['title'],
            "authors": row['authors'],
            "genre": row['genre'],
            "thumbnail": row.get('thumbnail', "https://via.placeholder.com/128x192?text=Brak+okładki"),
            "user_rating": user_rating
        })

    return result