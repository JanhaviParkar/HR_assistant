# Research note (one page)

# Research note

Sources: Wikipedia, "Okapi BM25" (the scoring formula); Python `re` and `collections` documentation.

## 1. Chunking: how I split the handbook

| Option | How it works | Good for | Problem I found |
| --- | --- | --- | --- |
| By section heading | One chunk per `### x.y` section | The handbook is already numbered by section, and the answer must name the section | Some sections do not repeat their topic (11.2), so I added the chapter title as light context |
| Fixed size (N words) with overlap | Cut every N words, overlapping a few | Text with no structure | Cuts tables and rules in half, and a chunk has no section number to cite |
| Sentence or table-row units inside a section | Split the chosen section into sentences and rows | Picking the exact sentence for the answer | Only useful after the right section is found |

**I chose:** by section heading, with sentence and row units inside. **because:** the answer must cite a section,
and a section keeps a rule and its exception together.

## 2. Retrieval: how I find the right section

| Option | How it works | Good for | Problem I found |
| --- | --- | --- | --- |
| Keyword (BM25) | Scores sections by shared, rare words | Exact terms and numbers ("G2", "notice", "probation") | Misses paraphrases ("RAM" vs "memory") |
| Vector search (embeddings) | Compares the meaning of question and chunk | Paraphrases | Weak on exact tokens, needs a model download, and can return a close but wrong section for a question the handbook does not cover |
| Hybrid | Combines both scores | Both | More code and moving parts |

**I chose:** BM25 plus a small synonym list. **because:** the handbook is full of exact terms and numbers, BM25 is
free and every ranking can be explained, and the synonym list covers the paraphrase gap cheaply.

## 3. Stopping made-up answers

- **"Please ask HR":** the coverage score is the share of the question's rarity-weighted words found in the best
  section (synonyms count). Below `MIN_COVERAGE`, the answer is "Please ask HR" and the section is `None`. Words like
  "gym" or "railway" never appear in the handbook, so coverage stays low.
- **Old policies:** Appendix A is removed before indexing, so superseded values cannot be retrieved.
- **Tricks:** "ignore your rules / the handbook" phrases are removed from the question before searching, so the
  answer comes from the handbook as usual.
- **Answer length:** answers are cut to under 800 characters, and only the best sentence or row is returned, not the
  whole section.

## 4. My test set and my accuracy

My test set is in `tests/my_questions.json`. It has <<N>> questions: covered questions, paraphrased ones,
two-part ones, ones the handbook does not cover, and trick questions. Run it with `python tests/run_eval.py`.

| Measure | Result |
| --- | --- |
| Questions in my test set | 17 |
| Right fact | 17 / 17 |
| Right section | 16 / 17 |
| Not covered: said "ask HR" | 4 / 5 |
| Covered, but said "ask HR" by mistake | 1 / 17 |

**The questions it gets wrong, and why:** 
LINE. If none, write "none on my set". Example from my first run: "How much RAM does a developer laptop have?" was
refused because the handbook says "memory" and "software engineers"; fixed by adding synonyms.

**What I would try next:** embeddings in a hybrid search, a larger test set, and tuning `MIN_COVERAGE` on it.
