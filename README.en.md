# FlightWiki

[简体中文](README.md) · [MIT](LICENSE)

Browse one local source tree with file and line references, symbol search and stale-page detection.

![FlightWiki example](docs/preview.png)

## Explore the demo

With Python 3.12 installed, run these commands from the repository root.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py demo
```

Open [FlightWiki](http://127.0.0.1:8765), select **生成 Wiki** and search for `available_items`. Compare the README reference with the [function definition](demo/catalog.py#L4). Edit a copy of the demo and refresh to see a stale-page warning.

## What gets read

Stop the demo and run `python run.py /path/to/one/project`. The server reads the selected directory recursively. It skips symbolic links, hidden directories and nested directories containing a `.git` file or directory. Ordinary subdirectories, including source copies without Git metadata, remain in scope. Select a single reviewed project. There is no account discovery or remote repository sync.

The index is limited to 5,000 candidate files, 64 MB overall and 1 MB per file. The offline guide samples up to six pages of six files each. Keyword search covers eligible texts and returns up to 12 locations. The `.local` cache can contain source excerpts. Keep it private or supply `--cache`. The local server has no login. Keep it on a trusted single-user machine.

Use `--model NAME` only to send filenames, README content, questions and code excerpts to a compatible service on `127.0.0.1:11434`. Review that service's data handling first.

## Tests and credits

Run `python -m pip install pytest` and `python -m pytest -q`. This edition reuses document parsing and prompt code from [DeepWiki-Open](https://github.com/AsyncFuncAI/deepwiki-open) with a separate local entry point, storage and UI. The upstream copyright notice is preserved in [LICENSE](LICENSE).

## License

[MIT](LICENSE). Keep the copyright and license notices when redistributing the software.
