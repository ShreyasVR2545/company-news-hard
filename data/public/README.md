# Openbenchmarks public company-news set

`company_news_public.jsonl` is the 100-question public set of the **Openbenchmarks Company News benchmark**.
It is redistributed unchanged (question and answer text), with two added fields.

- Source: [openbenchmarks/OB-Company-News](https://huggingface.co/datasets/openbenchmarks/OB-Company-News)
  (also served as `openbenchmarks/OB-News-Websearch`), file `data/eval.jsonl`, revision
  `cc30689f26647d28a673bbaa7b2f18dd2630e70d`, git blob `1fde8553d36b436abf2cc26ac9f3678eadd4f05d`.
- Author: [Openbenchmarks](https://openbenchmarks.com). Live board: <https://openbenchmarks.com/company-news>.
- License: [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/), as stated in the openbenchmarks.com
  footer ("Data CC-BY-4.0"). The Hugging Face card does not carry a license field.
- Added fields: `id` (`pub-001` to `pub-100`, in file order), `category_heuristic` (our rule-based guess;
  Openbenchmarks does not publish per-row categories), and `source` (repo and revision).

Rebuild it with `<python> scripts/fetch_public_set.py`. The script checks the download against the blob id
that Hugging Face reports.
