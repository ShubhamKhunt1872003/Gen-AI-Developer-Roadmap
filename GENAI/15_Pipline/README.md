# Job Ad Extraction Pipeline

Reads a folder of job ads, extracts the title, company, location and skills with an LLM, validates the result and saves it to a SQL database.

**One bad file doesn't stop the rest.**

## How it works

1. **Load:** read all `.txt` files from `ads/`
2. **Extract:** send each ad to the model and get JSON back
3. **Validate:** check the JSON with a Pydantic model
4. **Retry:** try up to 3 times, waiting 2 and 4 seconds. Empty files are not retried
5. **Save:** write to SQL with SQLModel, one row per file

Running it twice doesn't create duplicates. An existing file name is updated.

## Setup

```bash
pip install openai sqlmodel python-dotenv
```

Create a `.env` file with your API key:

```
LLM_API_KEY=your-key
```

The `JobAd` model and the API client are imported from the `12_StructuredOutput` folder, so keep both folders next to each other.

## Run

```bash
python load.py   # run the pipeline
python score.py       # measure the accuracy
```

Example output:

```
10 saved, 1 failed: ['empty.txt']
```

## Accuracy

Measured on 10 labelled practice ads in English and German (`labels.json`).
Model: `openai/gpt-oss-120b`, temperature 0.

| Field    | Before | After |
| -------- | ------ | ----- |
| Title    | 10/10  | 10/10 |
| Company  | 10/10  | 10/10 |
| Location | 9/10   | 10/10 |
| Skills   | 5/10   | 7/10  |

A skills list only counts as correct if every skill matches. Upper and lower case and the order are ignored.

### What I changed

I improved the prompt once:

- Tools named in the tasks now count as skills
- Spoken languages don't count as skills
- Fully remote jobs get the location "Remote"

### What still goes wrong

- The model sometimes adds optional skills ("nice to have")
- It sometimes adds skills that the company will teach

### Limits

The test set is small, and I used the same 10 ads to improve the prompt and to measure it. New ads could give a lower score.

## What I learned

- Valid JSON isn't always correct data, so results need to be checked against labels
- Accuracy per field shows problems that one total score hides
- Contradicting rules in a prompt lead to wrong results
