# Local intelligence foundation

The local assistant accepts JSON arrays of documents and parking inventory.
Document fields: document_id, source_url (HTTPS), retrieved_on (ISO date),
corpus (external or internal), text. Only ingest material with appropriate
rights and verified provenance. No real regulatory corpus is bundled.

Run: `python -m api.assistant_cli "parking duration" --duration 120 --documents documents.json --inventory inventory.json`.

Retrieval uses lexical overlap, not embeddings or a generative model.
The constraint engine excludes known duration violations and customer-only
parking for non-customers. Unknown opening hours and prices require review.
It deliberately emits no positive recommendations until eligibility is proven.
The CLI consumes supplied inventory; it does not call MCP yet.

Run evaluation: `python -m unittest discover -s tests -p test_parking_assistant.py -v`.

Remaining: curated source ingestion, time-specific rules, MCP orchestration,
browser UI, model evaluation and live deployment. No private project logs or
credentials belong in the repository.
