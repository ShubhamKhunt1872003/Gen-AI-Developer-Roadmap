# Semantic Search with Embeddings

A small Python exercise that runs the same queries through **keyword search** and **semantic search** and prints the results side by side. The search logic is written with NumPy, without a vector database, to show how it works.

## Example

Top result for each query, from 30 sentences about cleaning, programming and food:

| Query | Keyword search | Semantic search |
| --- | --- | --- |
| my flat is filthy | Vacuuming is included in every visit | The bathroom gets scrubbed and disinfected |
| red wine spilled on my rug | no matches | We remove stains from carpets |
| which language should I learn first | no matches | Python is great for beginners |
| how do I save older versions of my work | Git keeps track of your changes | Git keeps track of your changes |
| I want something sweet after dinner | no matches | Chocolate cake is a popular dessert |

Keyword search matched the first query only on the word "is", and the Git query only on "of". Semantic search found a relevant sentence each time, even with no useful words in common.

## How it works

1. **Embed:** Gemini's `gemini-embedding-001` model turns each sentence into a vector of 3072 numbers.
2. **Cache:** the vectors are saved to `vectors.npy`, so later runs only embed the queries.
3. **Compare:** cosine similarity scores each sentence vector against the query vector.
4. **Rank:** the three highest scores are returned.

Keyword search counts the words a sentence shares with the query.

## Run it

You need Python 3 and a [Gemini API key](https://aistudio.google.com/apikey).

```bash
python -m venv venv
source venv/Scripts/activate   # Windows Git Bash; on macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env           # then add your key to .env
python main.py
```

After editing a sentence or changing the model, delete `vectors.npy` so the vectors are rebuilt.

## Limitations

- Keyword search is deliberately basic: it matches exact words only and does not ignore common words such as "is".
- Semantic search always returns three results, even when nothing is relevant.
- Every sentence is compared with the query, which is fine for 30 sentences but slow for very large collections.
