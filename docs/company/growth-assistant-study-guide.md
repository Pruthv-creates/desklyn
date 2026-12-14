# AI Growth Assistant - Interview Study Guide

Dec 6, 2026 · Pruthvi

> **Background for the Desklyn repo.** The AI Growth Assistant is the company's second product, with its own repo. This is its interview study guide, copied on Dec 14 from the claude.ai doc of Dec 6. Nothing here is Desklyn work.

## Your 6-hour plan

You do not need to understand every line of code. You need to explain **what each part does, why it's there, and one tradeoff**. Interviewers for an intern or junior AI role test whether you get the ideas, not whether you memorised the code.

| When | Time | Do this |
| --- | --- | --- |
| Tonight 22:45 to 00:30 | 1h 45m | Run the app (`python run_eval.py`, then `streamlit run app.py`). Click every tab. Read sections "The project in plain English" and "Concepts 1 to 3". |
| Tonight 00:30 | - | Sleep. Seven hours of sleep is worth more than one extra hour of studying. |
| Tomorrow 10:00 to 12:00 | 2h | Read "Concepts 4 to 6" and "Concepts 7 to 9". For each concept, open the file named and find the function. Say the one-line answer out loud. |
| Tomorrow 12:30 to 14:00 | 1h 30m | Run the app on the sample data. Note 3 findings (best format, best hour, one rising topic) to quote in the demo. Practise the line: "The data is synthetic with realistic patterns; the importer is ready for a real Business Suite export." |
| Tomorrow 14:30 to 16:00 | 1h 30m | Practise the 5-minute demo out loud twice. Go through "Interview questions" and answer each in 2 or 3 sentences. |
| Tomorrow 16:00 to 17:40 | - | Break, eat, test camera, mic and screen share. Keep the app running. |
| 17:50 | - | Join the Meet link. |

**Skip:** exact maths of KMeans or silhouette, Streamlit layout code, the data generator, plotting code. Nobody will ask about those.

## The project in plain English

The app is a **growth coach for an Instagram account**. You give it a spreadsheet of past posts (caption, likes, comments, saves, reach, time). It tells you what is working, what is dying, which hashtags help, and answers questions like "what should I post next?" using only that account's real numbers.

**Analogy:** think of a new social media manager joining a brand. First they read every old post and tidy the notes (preprocessing). They group posts into themes like "recipes" or "travel" (clustering). They check which themes are growing (trend detection) and which hashtags pull in people (hashtag analysis). They read the comments to see the mood (sentiment). Finally they write a report binder, and when the boss asks a question, they flip to the right page and answer from it (RAG). The app does all of that automatically.

**The one sentence for the interview:** "It turns a creator's raw post data into topics, trends and hashtag insights with NLP and embeddings, then lets them ask questions through a RAG assistant that only answers from their own analytics and flags anything it can't back up."

The steps run in this order (the file for each is in brackets):

1. **Clean the text** (`src/preprocess.py`): strip emojis, links and punctuation, split into words, pull out hashtags, compute engagement rate.
2. **Turn captions into vectors** (`src/embeddings.py`): each caption becomes a list of 384 numbers that captures its meaning.
3. **Find topics and trends** (`src/trends.py`): group similar vectors, name each group, check if its engagement is going up or down.
4. **Score keywords and hashtags** (`src/keywords.py`).
5. **Read comment mood** (`src/sentiment.py`).
6. **Build the knowledge base + chat** (`src/rag.py`): write all findings as short text notes, store them in a vector database, and answer questions from them.
7. **Suggest new posts** (`src/recommend.py`) and **test the quality** (`src/evaluate.py`).

## Concepts 1 to 3: text in, meaning out

### 1. Text preprocessing and tokenization

**What it is:** computers can't read "Paneer wrap 💪 #highprotein https://...". Preprocessing cleans it to "paneer wrap" and keeps the hashtag separately. **Tokenization** splits text into pieces (tokens). Simple tokenization splits on spaces. **Stopwords** are filler words ("the", "is") that we drop because they carry no topic.

**Subword tokenization:** transformer models use a fixed vocabulary of about 30,000 pieces. A rare word like "bhurji" gets split into known pieces like `b`, `##hur`, `##ji`. That way the model never meets a word it can't handle. The "NLP Pipeline" tab shows this live.

**Engagement rate** = (likes + comments + saves + shares) / reach. We use a rate, not raw likes, so a post seen by 50,000 people is compared fairly with one seen by 5,000.

- **Code:** `clean_text`, `simple_tokenize`, `hf_tokenize`, `preprocess_df` in `src/preprocess.py`
- **Say in the interview:** "I clean captions with regex, pull out hashtags as their own feature, drop stopwords for keyword stats, and show the WordPiece tokens the transformer actually sees."

### 2. Embeddings

**What it is:** an embedding turns a sentence into a list of numbers (a vector) so that **sentences with similar meaning get similar numbers**. "Protein breakfast bowl" and "high protein oats" end up close together, even though they share almost no words.

**How closeness is measured:** **cosine similarity**, the angle between two vectors. 1 = same meaning, 0 = unrelated.

**Model used:** `all-MiniLM-L6-v2` from Sentence Transformers. It outputs 384 numbers per sentence, is small (about 80 MB), and runs fast on a laptop CPU.

- **Code:** `Embedder` in `src/embeddings.py`
- **Say in the interview:** "I picked MiniLM because it's fast on CPU and strong for short text like captions. For Hinglish captions I'd switch to a multilingual model."

### 3. Hugging Face models

**What it is:** Hugging Face is the main website and library for ready-made AI models. You load a trained model in 2 lines instead of training one yourself.

The project uses three:

| Model | Job | Where |
| --- | --- | --- |
| `all-MiniLM-L6-v2` | Turns captions and questions into vectors | `src/embeddings.py` |
| MiniLM tokenizer | Shows subword tokens | `src/preprocess.py` |
| `cardiffnlp/twitter-roberta-base-sentiment-latest` | Labels comments positive, neutral or negative | `src/sentiment.py` |

**Transformer in one line:** a model that reads every word while paying attention to all the other words, so "not bad" is understood as positive.

- **Say in the interview:** "I used the `pipeline()` API for sentiment with a RoBERTa model trained on tweets, because comments are short and informal like tweets."

## Concepts 4 to 6: finding patterns

### 4. Clustering and trend detection

**Clustering** = grouping similar things without being told the groups. We never tell the app "this post is about recipes". It finds that by itself, because recipe caption vectors sit close together.

**KMeans in one line:** pick k centre points, assign each post to its nearest centre, move each centre to the middle of its posts, repeat until nothing changes.

**Choosing k (how many topics):** we try k = 3 to 8 and keep the one with the best **silhouette score**. That score is high when posts are close to their own group and far from other groups.

**Naming the clusters (c-TF-IDF):** glue all captions in a cluster into one big text, then find the words that are common there but rare in other clusters. Those words become the label, like "protein, high protein, meal prep".

**Trend detection:** for each topic, take its average engagement rate per week. Then two checks:

1. Draw a best-fit line through the weekly numbers. A positive slope means it's going up.
2. Compare the last 6 weeks with everything before.

If the slope is positive **and** recent is more than 15% better, the topic is **Rising**. If both point down, it's **Declining**. Otherwise **Stable**.

- **Code:** `choose_k`, `cluster_topics`, `trend_table` in `src/trends.py`
- **Say in the interview:** "KMeans on the embeddings with k picked by silhouette, labelled with c-TF-IDF like BERTopic does, then a slope plus recent-versus-earlier test for trend status. Next step would be HDBSCAN or BERTopic to handle outlier posts."

### 5. Keywords and hashtags

**TF-IDF:** a word scores high if it appears a lot in one caption but not in every caption. It finds the important words and ignores common ones.

**KeyBERT-style keyphrases:** list every 1 to 3 word phrase in a caption, embed each one, and keep the phrases whose meaning is closest to the whole caption. **MMR** (Maximal Marginal Relevance) then makes sure we don't return 5 near-duplicates like "protein", "high protein", "protein bowl".

**Hashtag lift:** for each hashtag, average engagement rate of posts using it divided by the account's average. Lift 1.5x means posts with that tag do 50% better.

**Hashtag recommender:** for a new draft caption, find the 10 most similar past posts, then score their hashtags by similarity times lift.

- **Code:** `tfidf_keywords`, `keybert_style`, `hashtag_performance`, `suggest_hashtags` in `src/keywords.py`
- **Say in the interview:** "Lift is correlation, not proof. A tag might look strong just because it's used on Reels, so I'd control for format before trusting it."

### 6. Sentiment analysis

**What it is:** labelling each comment positive, neutral or negative with a pretrained RoBERTa model. Then we show the share of each mood per topic, so you can spot a topic where the audience is getting annoyed.

- **Code:** `comment_sentiment` in `src/sentiment.py`
- **Say in the interview:** "The model came from Hugging Face and was trained on tweets, which match short Instagram comments. Its weak spot is Hinglish and sarcasm."

## Concepts 7 to 9: RAG, guards, evaluation

This is the part the job is mostly about. Spend the most time here.

### 7. RAG (Retrieval-Augmented Generation)

**The problem:** an LLM like Llama has never seen this creator's numbers. Ask it "what's my best format?" and it will **make up** a confident answer. That's called a **hallucination**.

**The fix (RAG):** before asking the LLM, **retrieve** the relevant facts and paste them into the prompt. Then tell the LLM: answer only from these facts. It's an open-book exam instead of a memory test.

**How it's built here:**

1. **Knowledge base:** all analytics are written as about 170 short text notes. Examples: "Reel: 8.03% average engagement over 77 posts", one note per topic, one per month, one per post.
2. **Vector database:** each note is embedded and stored in **FAISS**, a library that finds the closest vectors fast. A vector database is just "search by meaning" instead of "search by exact word".
3. **Retrieval:** the question is embedded and FAISS returns the 6 most similar notes. Posts outnumber summary notes 10 to 1, so summary notes and post notes are picked separately. A small bonus is also added when question words match a note's title (this is called **hybrid search**).
4. **Generation:** the notes plus the question go to Groq's Llama model with rules: cite notes as \[D2\], use exact numbers, say "I don't have that" if it's missing.

**Chunking question:** normally RAG splits long documents into chunks. Here each note is already one small fact, so no splitting is needed, and every citation points at exactly one fact.

*(Diagram in the original doc, not included in this copy: RAG assistant flow · 8 steps, 1 refusal branch.)*

The flow above is what happens to every question. A bad question is stopped before the LLM, and a bad answer is flagged after it.

### 8. Hallucination safeguards

| Guard | What it catches | When |
| --- | --- | --- |
| Injection filter | "Ignore previous instructions..." | Before |
| Scope guard | Off-topic questions like cricket scores | Before |
| Relevance threshold | Questions the data can't answer | Before |
| Strict system prompt | Answering outside the notes, missing citations | During |
| Citation check | Citing a note that wasn't retrieved | After |
| Number check | Any number in the answer that isn't in the notes | After |
| Groundedness score | Sentences that don't match any note | After |

**Why the number check matters most:** in analytics, the worst mistake is a made-up percentage. The app pulls every number out of the answer and checks it exists in the retrieved notes, allowing for rounding (5.4% matches 5.43%).

- **Code:** `GrowthAssistant.ask` and `unsupported_numbers` in `src/rag.py`
- **Say in the interview:** "Guards in layers: block bad input, retrieve with a threshold, force citations, then verify citations and numbers after generation."

### 9. Evaluation

**Why:** without a test you can't say whether a change made the assistant better or worse.

The test set has 12 questions: 8 real ones, each with the type of note that should be retrieved, plus 4 that must be refused (cricket, coding, capital of Australia, an injection attempt).

| Metric | Meaning |
| --- | --- |
| Retrieval hit rate | Did the right note show up in the top results? |
| Guard accuracy | Answered the 8 real questions and refused the 4 bad ones? |
| Groundedness | How closely answer sentences match the retrieved notes |
| Numeric faithfulness | Share of answers with zero made-up numbers |
| Answer relevance | How closely the answer matches the question |

Recommendations are checked too: are ideas closer to rising topics than declining ones, do they reuse proven hashtags, and do they quote real numbers?

- **Code:** `run_eval` in `src/evaluate.py`, `evaluate_ideas` in `src/recommend.py`
- **Say in the interview:** "Next I'd add LLM-as-judge or RAGAS faithfulness scores, and A/B test the recommendations on real engagement."

## Using real Instagram data

The best source is **your own Instagram affiliate account**, or a relative's account **with their permission**. Don't scrape a brand. The app now reads Instagram's own export file directly: upload it in the sidebar and it matches the columns automatically.

| Option | Has reach and saves? | Verdict |
| --- | --- | --- |
| Your own professional account | Yes | Best: authentic, your data, no permission issues |
| Relative's creator or business account | Yes | Good: they export the file and send it to you |
| A brand's public page | No, only public likes and comments | Skip: scraping breaks Instagram's terms and the key numbers aren't public |

**How to get the export (5 to 10 minutes):**

1. The account must be a **Professional account** (Creator or Business). Switching is free in Instagram settings. Insights only exist for posts made after the switch, so an account that switched today won't have history.
2. On a laptop, open **Meta Business Suite** (business.facebook.com) with that Instagram account connected.
3. Go to **Insights**, then the **Content** section, pick Instagram and the longest date range available.
4. Click **Export data** and download the CSV.
5. In the app sidebar, upload the file. Check the "Import notes" box: it lists which columns were matched and anything it had to assume.

Meta moves these menus around, so if a label looks different, look for "Insights" and "Export". The in-app Instagram export from the professional dashboard [needs a Meta One plan](https://www.meta.com/help/subscriptions/882345181477896/), so Business Suite on desktop is the free route.

**What to expect with real data:**

- You need at least 12 posts. 50 or more makes topics and trends meaningful.
- Exports usually **don't include comment text**, so the sentiment chart will be empty. That's fine. Say "sentiment works when comment text is available, I demoed it on the sample set".
- If there's no follower column, the overview shows total likes instead.
- Small accounts may show fewer topics. Use the "Topic clusters (k)" slider if the groups look wrong.

**Privacy:** if you use a relative's account, don't show their handle on screen. Call it "a real creator account I had permission to use".

**Plan B if no export arrives by 2 PM:** demo the sample data and say so honestly. "The data is synthetic, generated with realistic patterns, and the importer is ready for a real Business Suite export." Interviewers respect that more than a fake claim.

## Interview questions

Answer each in 2 or 3 sentences. Practise them out loud: reading them isn't enough.

| Question | Short answer |
| --- | --- |
| Walk me through your project. | Use "the one sentence" from the plain-English section, then demo: Overview, Trends, Assistant, Evaluation. |
| What is RAG and why use it? | Retrieve relevant facts, then let the LLM answer from them. LLMs don't know private data and will make things up. RAG grounds them in real data without retraining. |
| What's an embedding? | A list of numbers representing meaning. Similar meaning gives similar vectors, measured with cosine similarity. |
| Why FAISS? What other vector databases exist? | FAISS is fast and free for a local demo. In production: Qdrant, Pinecone, Chroma, pgvector, Weaviate, which add storage, filtering and scaling. |
| How do you stop hallucinations? | Layers: input filters, relevance threshold, a strict prompt with citations, low temperature, then checking citations and every number after generation. |
| How did you pick the number of clusters? | Silhouette score for k from 3 to 8, and the user can override it. |
| What's TF-IDF? | Word importance: frequent in this document, rare across all documents. |
| Fine-tuning vs RAG? | Fine-tuning changes the model's behaviour or style. RAG gives it fresh facts. For data that changes daily, like analytics, RAG is the right choice. |
| How would you evaluate it in production? | A labelled question set, LLM-as-judge or RAGAS for faithfulness, user thumbs up and down, and A/B testing whether recommendations raise engagement. |
| What would you improve? | Real API ingestion, BERTopic for topics, a reranker after FAISS, multilingual models for Hinglish, a FastAPI backend. |
| What was hard? | Off-topic questions slipped through at first, so I combined a similarity threshold with a check for analytics vocabulary. And summary notes got drowned out by 150 post notes, so I retrieve them separately. |

**If you don't know an answer:** say "I haven't used that yet, but here's how I'd approach it" and reason out loud. Never bluff. Interviewers forgive gaps, not made-up answers.

**Be honest that you built it fast with AI help if asked.** Say: "I used AI tools to move fast, then went through every part so I can explain and change it." That's normal in 2026, and it only works if you can actually explain each part. That's what tonight is for.
