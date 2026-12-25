# Incident Copilot

A customer reports a problem. Incident Copilot reads the ticket and the logs and tells the support engineer how bad it is and where to look first.

## What it is

A support engineer opens a new ticket. It says "nobody can log in since this morning" and there are some log lines below it. Now the engineer has to work out three things. How serious is this? What is probably wrong? Did we see this before?

Incident Copilot gives a first answer to all three. It searches your own help articles for similar problems. Then an AI model reads the ticket and the logs and those articles together and fills in a short report.

```mermaid
flowchart LR
    T["Ticket and logs"] --> S["Search your help articles"]
    S --> M["AI model reads all of it"]
    T --> M
    M --> R["How serious and why and what to do next"]
```

The engineer still decides. This is a head start and not a verdict.

## Example

The sample ticket in this repository comes from a made up company:

> Multiple users on our team are getting redirected back to the login page immediately after entering their credentials. Started around 9am ET today.

You send the ticket and get back a report in this shape. This is the sample answer from my tests and not a live run. I left out two small fields.

```json
{
  "ticket_id": "TCK-10432",
  "severity": "SEV1",
  "business_impact_summary": "All Northwind Traders support staff are locked out of the dashboard, blocking their ability to serve their own customers.",
  "probable_root_causes": [
    "SSO token expiring mid-session due to stale client cache",
    "Clock skew between app server and identity provider"
  ],
  "recommended_next_steps": [
    "Check IdP token TTL configuration for the northwind user pool",
    "Verify clock sync between auth-service hosts and the IdP",
    "Ask the customer to clear cached tokens and retry"
  ],
  "related_kb_articles": [
    { "id": "kb-001", "title": "Login failures after SSO token expiry" }
  ],
  "confidence": 0.82
}
```

In plain words:

| Field | What it tells you |
|---|---|
| `severity` | How bad it is. `SEV1` is a full outage and `SEV4` is a small flaw |
| `business_impact_summary` | What the customer cannot do right now |
| `probable_root_causes` | What is probably wrong. The most likely one comes first |
| `recommended_next_steps` | What to check now |
| `related_kb_articles` | Which of your own articles fit. You can open them and check |
| `confidence` | How sure the model says it is. From 0 to 1 |

## Why I built it

The first minutes of an incident go into reading and searching and not into fixing. Often the answer is already in some old article. Nobody finds it in time.

A chat bot alone does not solve that. It does not know your articles and it sounds just as sure when it is wrong. So this tool looks into your articles first. It tells the model not to make up causes that the ticket does not support. And it shows which articles it used.

## When to use it

* You get many tickets and want a first sorting
* You have help articles that nobody finds when it matters
* You want the answer as clean data that another system can read

## When not to use it

* **To close tickets on its own.** The model can be wrong. A person should look at every report.
* **Without articles of your own.** It still answers then. But it is only a guess from the ticket.
* **With customer data that may not go to the cloud.** The ticket is sent to your Azure account.

## Get started

You need Python 3.10 or newer and an [Azure](https://azure.microsoft.com/free) account. Azure is the cloud of Microsoft. Using the models costs a little money there.

**1. Get the code**

```
git clone https://github.com/jaswanthkarjalaeshwar/incident-copilot.git
cd incident-copilot
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

On a Mac or on Linux type `source .venv/bin/activate` in the fourth line.

**2. Create three things in the Azure portal**

| What | What it is for | What to copy |
|---|---|---|
| Azure OpenAI | Runs the AI models. Deploy `gpt-4o` and `text-embedding-3-small` and keep those names | Endpoint and key |
| Azure AI Search | Finds the right articles. The free tier is enough | URL and admin key |
| Storage account | Keeps uploaded screenshots | Connection string |

**3. Fill in your keys**

Copy `.env.example` to a new file named `.env` and put in the values. The `.env` file is ignored by git. So your keys stay on your computer.

**4. Load the sample articles and start**

```
python -m scripts.seed_kb_index
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs in your browser. There you can try everything by clicking. The file `sample_data/sample_ticket.json` is a good first ticket.

To use your own articles replace `sample_data/kb_articles.json` and run the first line again.

## Is it safe?

* Your keys live only in the `.env` file. That file never goes to GitHub.
* Tickets and logs and screenshots go to your own Azure account.
* The API has no login yet and accepts calls from any website. So run it on your own computer only.

## What it cannot do

* It does not look at screenshots. It stores them and tells the model that there is one.
* It does not warn you when the confidence is low. It only shows the number.
* I have no test yet that measures how often the severity is right. The automatic tests use a fake model.
* It does not connect to a ticket system. You send tickets through the API.

## For technical readers

FastAPI with Azure OpenAI and Azure AI Search and Azure Blob Storage. The answer is checked with Pydantic before it goes out.

| Endpoint | What it does |
|---|---|
| `POST /tickets/triage` | Takes a ticket and returns the report |
| `POST /tickets/attachments` | Stores a file and returns its address |
| `GET /kb/search?q=` | Searches the articles only. Good for checking the search |
| `GET /health` | Says that the server is running |

| File | What it does |
|---|---|
| `app/triage.py` | The prompt and the check of the answer |
| `app/rag.py` | Turns a ticket into a search and puts the found articles into the prompt |
| `app/azure_search_client.py` | The search index. It mixes keyword search and vector search |
| `app/azure_openai_client.py` | The only place that calls a model |
| `scripts/seed_kb_index.py` | Creates the index and loads the articles |

<details>
<summary>Why keyword search and vector search together</summary>

Tickets are short and full of exact words like error codes. Keyword search is good at those. Vector search finds articles that mean the same thing in other words. Together they miss less.

</details>

<details>
<summary>Changing the embedding model</summary>

The index is built for vectors with 1536 numbers. That fits `text-embedding-3-small`. For `text-embedding-3-large` change `EMBEDDING_DIMENSIONS` in `app/azure_search_client.py` to 3072. Then delete the old index and run the seed script again.

</details>

<details>
<summary>Tests</summary>

```
python -m pytest
```

All calls to Azure are replaced with fakes. So the tests need no keys and no internet.

</details>

## License

MIT. See [LICENSE](LICENSE).
