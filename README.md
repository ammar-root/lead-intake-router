# Lead intake router

> **Sample project.** Built with AI assistance as a small demonstration of an automation workflow. Sample data is made up.

Small automation: a webhook (or JSON file) of inbound messages goes in, each one is parsed (name, email, phone), classified (sales / support / spam / general) and sent to a queue. Spam is never replied to. Pure Python standard library. The LLM classifier in `classify_llm` is optional (needs `OPENAI_API_KEY`) and is not covered by tests.

    python router.py sample_messages.json
    python router.py --serve 8080    # listens on 127.0.0.1 only, no authentication; then POST a JSON message
    python test_router.py

The same flow maps to n8n as: Webhook -> Code node (extract) -> Switch (label) -> Gmail/Sheets.

## License

MIT
