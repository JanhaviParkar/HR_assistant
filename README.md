# AZ4C Campus Assignment, Level 4: HR policy assistant

Welcome. This is the level 4 problem in AZ4C's campus drive. It should take **about 15 to 20 hours**, and you have
**4 days** to submit it. You only need free tools: Python 3.10 or newer, Git and a GitHub account. A free local
model (Ollama) is optional.

Level 4 is hard on purpose. **An unfinished solution with clear reasoning can score more than a finished level 1.**
If you run out of time, stop, and write down what works, what doesn't, and what you would do next.

> **Keep the `assistant` folder and its function names as they are.** Our hidden tests run your code through
> them, so a renamed or moved folder can't be graded. Add your own files and modules around them. We grade
> one problem: if you started another level first, delete that level's folder before you hand in.

## The business problem

Tarangini Softworks (a made-up company) has 1,200 employees and a long employee handbook: 25 chapters, over 100
numbered sections, tables and appendices. Every day HR answers
the same questions: "How many leaves do I have?", "Can I work from home on Friday?", "What is the hotel limit in
Pune?". The answers are all in the handbook, but nobody reads it.

HR wants an assistant that:

1. answers **only from the handbook**, never from general knowledge;
2. says **which section** the answer comes from (for example "4.2 Earned leave"), so people can check it;
3. replies **"Please ask HR"** when the handbook doesn't cover the question, instead of guessing.

A wrong answer here is worse than no answer: an employee who is told the wrong notice period can lose money.

## Get started

```bash
python data/generate.py --me your.email@example.com   # use the email your invitation was sent to
pip install -r requirements.txt
python -m pytest            # the sample tests: they fail until you write your code
```

`generate.py` makes **your own** `data/handbook.md` and `data/sample_qa.json`. Every student's handbook has
different numbers, so please use the email your invitation was sent to.

Read the handbook before you write code. Look for the tricky parts: an old policy replaced by a new one, exceptions,
tables, sections that look alike, worked examples.

## Step 1: research first (RESEARCH.md)

Before you build, find out how this is usually done, and fill in `RESEARCH.md` (one page). Compare at least:

- **Chunking:** how to split a long document (by heading, by fixed size, with overlap...). What goes wrong with each?
- **Retrieval:** keyword search (for example BM25), vector search (embeddings), and hybrid (both). Which fits a
  handbook full of numbers and section names?
- **Stopping made-up answers:** how does your assistant know when the handbook doesn't answer the question?
- **Your test set:** write **at least 20 questions** with the right answer and section (include some the handbook
  does not cover, and some phrased differently from the handbook). Report your own accuracy on them.

## Step 2: build the assistant

Write `answer(question)` in `assistant/qa.py`. Its docstring is the contract:

```python
answer("How many earned leaves do I get?")
# {"answer": "You get 18 days of earned leave a year.", "section": "4.2 Earned leave"}

answer("Does the company pay for my gym?")
# {"answer": "The handbook does not cover this. Please ask HR.", "section": None}
```

You choose the method. Some options:

- **No model:** keyword retrieval plus rules to pull out the right sentence. Free, fast, and you can explain every
  answer.
- **With a model:** retrieve the right sections, then ask a model to answer from them only. `assistant/llm.py` calls
  any OpenAI-compatible endpoint (Ollama on your laptop is free; Azure for Students also works). Read its docstring.

You may use any library (list it in `requirements.txt`). Two rules:

- Always read the handbook with `load_handbook()`: we test on a handbook you have not seen (same sections, different
  numbers), so answers typed into your code will be wrong.
- We test with **our own model settings** (`LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`), so don't hard-code yours, and
  never commit an API key.

## Deliverables

1. A **public GitHub repository** with your code, your own tests in `tests/`, and this README with your notes below.
2. `RESEARCH.md`, filled in.
3. A **video of at most 5 minutes** (screen and voice): run your assistant on a few questions, including one it
   should refuse, and explain one design choice in your own words. Upload it unlisted to YouTube, Loom or Google
   Drive.

## How we score (100 points, plus a level 4 bonus of 15)

| Part | Points |
| --- | --- |
| Hidden tests: 30 questions on a handbook you haven't seen (right fact, right section, "ask HR" when it isn't there) | 50 |
| RESEARCH.md: what you compared, what you chose and why, your accuracy on your own test set | 15 |
| Video | 15 |
| Code quality | 10 |
| Your own tests | 5 |
| README notes and an honest AI-use note | 5 |

In the hidden tests, **a made-up answer to a question the handbook doesn't cover costs you points**; "Please ask HR"
does not. Some questions are phrased differently from the handbook, some have two parts, and some try to trick the
assistant.

## Rules

- Your own work. AI tools (ChatGPT, Copilot, others) are allowed: say how you used them in your notes. Be honest: it
  counts, and you must be able to explain your code in the video.
- Don't edit the generated data files. Don't commit API keys.

## Submit

Push your work to a public GitHub repository, then use the submit link in your invitation email to send us the
repository link and the video link before the deadline.

## Your notes

### How to run (Windows, Python 3.11)

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python data/generate.py --me YOUR_INVITATION_EMAIL
python -m pytest
python tests/run_eval.py
```

`run_eval.py` measures accuracy on my own questions in `tests/my_questions.json`. To try one question:

```powershell
python -c "from assistant import answer; print(answer('How many casual leaves do I get?'))"
```

**No model is used.** The assistant is rule-based (BM25 retrieval plus sentence and table-row extraction). It uses
only the Python standard library, needs no API key or internet, and gives the same answer every time.
`assistant/llm.py` is left untouched and unused.

### How it works

1. **Chunking:** the handbook is split by `###` section. Appendix A (superseded policies) is dropped before indexing,
   so old policies can never be returned. Each section also gets its chapter title as light context.
2. **Retrieval:** BM25 over the sections, with the section title weighted x3, plus a small synonym list
   (for example "wedding" = marriage, "RAM" = memory).
3. **"Please ask HR" rule:** a coverage score measures how much of the question's important words (weighted by
   rarity) appear in the best section. Below `MIN_COVERAGE`, the answer is "Please ask HR" with `section: None`.
4. **Answer:** the best-matching sentence or table row from that section, kept under 800 characters.
5. **Tricks:** phrases such as "ignore your rules" are removed from the question; the rest is answered or refused
   normally.
6. **Two-part questions:** split on `?` and on "and what/how...". Each part is answered, and the section of the first
   part is returned.

### What was hard

- **Paraphrases:** the handbook says "memory" and the employee says "RAM". Fixed with a synonym list. The cost is
  that every new paraphrase needs an entry.
- **Sections that do not repeat their topic:** section 11.2 never says "health insurance", because that is in the
  chapter title. Fixed by letting sections inherit the chapter title.
- **Refuse or guess:** a wrong answer costs more than "Please ask HR", so the threshold leans towards refusing.


### What I would improve with more time

- Embeddings in a hybrid search, so paraphrases do not need a hand-made synonym list.
- An optional model step that reads only the top 3 sections, with its numbers checked against the section text.
- A bigger test set (50+ questions), and tuning `MIN_COVERAGE` on it.

### AI use note

I did not use a language model inside the assistant: it is fully rule-based. I did use an AI chat assistant
(Claude & ChatGPT) while developing. It suggested the BM25-plus-coverage design and drafted the
first version of the code, the tests and these notes. I set up and ran everything myself, wrote my own test
questions, found failures with `run_eval.py` (for example "RAM" vs "memory") and fixed them with synonyms and
chapter-title context. I can explain every file.