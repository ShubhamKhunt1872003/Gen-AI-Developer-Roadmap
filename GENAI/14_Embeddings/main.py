"""Compare keyword search with semantic (embedding) search on the same sentences.

Keyword search counts shared words. Semantic search compares meaning, so it can
match "my flat is filthy" to a cleaning sentence without any word in common.
"""

import os
from operator import itemgetter
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

EMBEDDING_MODEL = "gemini-embedding-001"
VECTORS_FILE = Path(__file__).parent / "vectors.npy"
TOP_K = 3

SENTENCES = [
    # Cleaning
    "We offer apartment cleaning",
    "Our team washes windows inside and out",
    "Book a deep clean before moving day",
    "We remove stains from carpets",
    "The bathroom gets scrubbed and disinfected",
    "Vacuuming is included in every visit",
    "We bring eco-friendly soap and sponges",
    "Office desks are dusted every evening",
    "Ask us to empty the bins",
    "The oven will shine like new",
    # Programming
    "Python is great for beginners",
    "A loop repeats the same code",
    "Fix the bug before you deploy",
    "Functions make code easier to reuse",
    "Store user data in a SQL database",
    "Git keeps track of your changes",
    "Write tests to catch errors early",
    "An API lets two programs talk",
    "Use a virtual environment for each project",
    "FastAPI builds web services quickly",
    # Food
    "Fresh pasta cooks in three minutes",
    "Add garlic and olive oil to the pan",
    "This curry is very spicy",
    "Bake the bread until it is golden",
    "Chocolate cake is a popular dessert",
    "Soup keeps you warm in winter",
    "Breakfast includes eggs and toast",
    "Grill the vegetables with some salt",
    "Sushi is made with rice and fish",
    "Fruit salad is a healthy snack",
]

# Worded to share few or no useful words with the sentences above.
QUERIES = [
    "my flat is filthy",
    "red wine spilled on my rug",
    "which language should I learn first",
    "how do I save older versions of my work",
    "I want something sweet after dinner",
]


def create_client():
    """Create an OpenAI client that talks to Gemini's OpenAI-compatible API."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise SystemExit("GEMINI_API_KEY is missing. Add it to the .env file.")

    return OpenAI(
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
        api_key=api_key,
    )


def embed(client, texts):
    """Turn a list of texts into a 2D array with one vector (row) per text."""
    response = client.embeddings.create(model=EMBEDDING_MODEL, input=texts)
    return np.array([item.embedding for item in response.data])


def load_vectors(client):
    """Load the sentence vectors from disk, or create and save them.

    Only a change in the number of sentences is detected. After editing a
    sentence or changing the model, delete vectors.npy to rebuild it.
    """
    if VECTORS_FILE.exists():
        vectors = np.load(VECTORS_FILE)
        if len(vectors) == len(SENTENCES):
            return vectors

    vectors = embed(client, SENTENCES)
    np.save(VECTORS_FILE, vectors)
    return vectors


def cosine_similarity(a, b):
    """Compare the direction of two vectors: closer to 1 means more similar."""
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))


def top_results(scores, top_k):
    """Pair each sentence with its score and return the top_k best pairs."""
    results = sorted(zip(SENTENCES, scores), key=itemgetter(1), reverse=True)
    return results[:top_k]


def semantic_search(client, query, vectors, top_k=TOP_K):
    """Rank sentences by how close their meaning is to the query."""
    query_vector = embed(client, [query])[0]
    scores = [cosine_similarity(query_vector, vector) for vector in vectors]
    return top_results(scores, top_k)


def keyword_search(query, top_k=TOP_K):
    """Rank sentences by shared words, leaving out those that share none."""
    query_words = set(query.lower().split())
    scores = [len(query_words & set(s.lower().split())) for s in SENTENCES]
    return [result for result in top_results(scores, top_k) if result[1] > 0]


def main():
    client = create_client()
    vectors = load_vectors(client)

    for query in QUERIES:
        print(f"\nQuery: {query}")

        print("  Keyword search (shared words)")
        keyword_results = keyword_search(query)
        if not keyword_results:
            print("    no matches")
        for sentence, score in keyword_results:
            print(f"    {score}      {sentence}")

        print("  Semantic search (cosine similarity)")
        for sentence, score in semantic_search(client, query, vectors):
            print(f"    {score:.3f}  {sentence}")


if __name__ == "__main__":
    main()
