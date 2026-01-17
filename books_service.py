import requests
from urllib.parse import quote_plus

GOOGLE_BOOKS_API_KEY = "AIzaSyAjJgHxqR8IQQ9Ndj1oczyV9NBu-khQHmo"

BASE_URL = "https://www.googleapis.com/books/v1/volumes"

def search_books(query, max_results=12):
    if not GOOGLE_BOOKS_API_KEY or "...." in GOOGLE_BOOKS_API_KEY:
        return [{"error": "Brak poprawnego klucza API"}]

    params = {
        "q": quote_plus(query),
        "maxResults": max_results,
        "key": GOOGLE_BOOKS_API_KEY,
    }

    try:
        r = requests.get(BASE_URL, params=params, timeout=10)
        r.raise_for_status()
        data = r.json()

        results = []
        for item in data.get("items", []):
            vi = item.get("volumeInfo", {})
            book = {
                "book_id": item["id"],
                "title": vi.get("title", "Brak tytułu"),
                "authors": ", ".join(vi.get("authors", ["Nieznany autor"])),
                "genre": ", ".join(vi.get("categories", ["Brak gatunku"])),
                "thumbnail": vi.get("imageLinks", {}).get("thumbnail") or
                             vi.get("imageLinks", {}).get("smallThumbnail") or
                             "https://via.placeholder.com/128x192?text=Brak+okładki",
                "google_average": vi.get("averageRating")
            }
            results.append(book)
        return results

    except Exception as e:
        return [{"error": str(e)}]