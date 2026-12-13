# Optional archive provenance

The original demo in `demo/calls.jsonl` was written for this project and is covered by the project MIT License. Its people, organizations, and conversations are fictional.

The optional corpus is [SalesTranscriptQA](https://huggingface.co/datasets/EndgameLabs/SalesTranscriptQA) by Endgame Labs, maintained by Kyle Wild. It derives from [CRMArena-Pro](https://huggingface.co/datasets/Salesforce/CRMArenaPro) by Salesforce AI Research. See the [research paper](https://arxiv.org/abs/2505.18878) and the [upstream attribution notice](https://huggingface.co/datasets/EndgameLabs/SalesTranscriptQA/blob/183bd79178a3555351d25400225001a9b27ecc2f/NOTICE.md).

The importer pins revision `183bd79178a3555351d25400225001a9b27ecc2f`, verifies the B2B and B2C ZIP checksums, and reformats the source into SQLite fields and numbered transcript lines. The optional data is licensed under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). [LICENSE-DATA.txt](LICENSE-DATA.txt) retains the upstream license text. The project's MIT license covers the importer and original demo.
