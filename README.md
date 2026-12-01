# company-news-hard

A small, rigorous prototype of a harder split for the
[Openbenchmarks Company News benchmark](https://openbenchmarks.com/company-news). The aim is to restore
separation between web search APIs on single-call, snippet-only company-news lookups, and to check how
reliable the LLM judge is. Everything runs on free tiers.

**Status: work in progress.** This is a prototype, not a leaderboard. It is not affiliated with Openbenchmarks.

## Attribution

The search protocol, judging rule and public control set come from Openbenchmarks:
[harness](https://github.com/openbenchmarks-labs/OB-Company-News) (MIT) and
[public dataset](https://huggingface.co/datasets/openbenchmarks/OB-Company-News) (CC-BY-4.0).
See [data/public/README.md](data/public/README.md) and [docs/RECON.md](docs/RECON.md).

## License

Code: MIT ([LICENSE](LICENSE)). Data: CC-BY-4.0 (see the README in each `data/` folder).
