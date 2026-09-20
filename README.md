# dictz

**Offline dictionary lookup over plain TSV files — exact, prefix and fuzzy search. Zero dependencies.**

[![CI](https://github.com/efealtiparmakoglu/dictz/actions/workflows/ci.yml/badge.svg)](https://github.com/efealtiparmakoglu/dictz/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org)

```
$ dictz cat --dict ~/dict.tsv
cat (noun): a small domesticated feline
cat (verb): to vomit (informal)
```

`dictz` looks up words in any open-licensed TSV dictionary (WordNet exports
work great). Search falls back gracefully: exact match, then prefix, then
fuzzy (bounded Levenshtein) — or force a mode explicitly.

## Why dictz

- **Offline forever.** The dictionary is a plain TSV file you own; nothing
  ever touches the network.
- **Accent/case-insensitive matching.** `cafe` finds `café`.
- **Bounded fuzzy search.** Levenshtein distance with early exit; results
  ordered by distance then word.
- **Zero dependencies.** Python 3.9+ standard library only.

## Dictionary format

One sense per line, TAB-separated (lines starting with `#` are comments):

```
word<TAB>part-of-speech<TAB>definition
```

## Usage

```sh
dictz cat --dict ~/dict.tsv            # exact (auto fallback chain)
dictz ca --mode prefix --dict ~/dict.tsv
dictz cta --mode fuzzy -f 2 --dict ~/dict.tsv
DICTZ_PATH=~/dict.tsv dictz cat
```

## Development

```sh
python3 -m unittest discover -s tests
```

## License

MIT — see [LICENSE](LICENSE).
