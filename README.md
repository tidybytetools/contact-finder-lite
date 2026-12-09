<p>
  <a href="https://github.com/tidybytetools">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/tidybytetools/base64-lite/main/assets/tidybytetools-lockup-dark.png">
      <img alt="Tidy Byte Tools" src="https://raw.githubusercontent.com/tidybytetools/base64-lite/main/assets/tidybytetools-lockup-light.png" height="44">
    </picture>
  </a>
</p>

# contact-finder-lite

[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](https://github.com/tidybytetools/contact-finder-lite/blob/main/LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![Tests](https://github.com/tidybytetools/contact-finder-lite/actions/workflows/tests.yml/badge.svg)](https://github.com/tidybytetools/contact-finder-lite/actions/workflows/tests.yml)

Free tool that finds the public contact details on one website: emails (also written like name [at] site [dot] com), phone links, and LinkedIn, X, Facebook and Instagram pages. It checks the home page plus a few contact and about pages.

Need it at scale in the cloud? The pay-per-use [Website Contact Finder - Emails, Phones & Socials](https://apify.com/tidybytetools/website-contact-finder?utm_source=github&utm_medium=readme&utm_campaign=contact-finder-lite) on Apify costs $0.004 per website scanned, failed sites and repeats free. It scans whole lists of websites at once, checks up to 20 pages per site, finds 9 social networks (YouTube, TikTok, GitHub and more), and works from the Apify API, n8n, Make and MCP.

Plain code, not AI, so the same input always gives the same output. Runs on your own computer. Your files are never changed. MIT license. Python 3.10 and newer, on Windows, Mac and Linux.

Also searched as: ES: buscar correos de una web / PT: encontrar e-mails de sites / DE: Kontaktdaten von Websites finden / FR: trouver les e-mails d'un site / JA: ウェブサイト 連絡先 抽出

## Install

```
pip install git+https://github.com/tidybytetools/contact-finder-lite
```

Or use pipx, which keeps it in its own space: `pipx install git+https://github.com/tidybytetools/contact-finder-lite`

## Example

A real run on the sample file in this repo:

```
$ cd samples/site && python3 -m http.server 8000 &
$ contact-finder-lite http://localhost:8000
http://localhost:8000/  (3 pages checked)
emails:    catering@maple-bakery.test, orders@maple-bakery.test
phones:    +15125550142
facebook:  https://www.facebook.com/maplebakery
instagram: https://www.instagram.com/maplebakery
```

## Use it

```
contact-finder-lite example.com
contact-finder-lite https://example.com --json
contact-finder-lite example.com --max-pages 6 --delay 2
```

Run `contact-finder-lite --help` to see every option.

## Good to know

- It only reads. It prints the results (add `--json` for scripts) and never changes or writes files.
- Exit codes: `0` all good, `1` some items failed or need a look, `2` bad input or options. Handy in scripts and CI.
- Add `-v` to see what it is doing.

## Honest limits (this is the free version)

- One website per run, up to 6 pages.
- LinkedIn, X, Facebook and Instagram only.
- No JavaScript: details that only show after the page runs scripts are missed.
- It finds what a site shows in public. It does not guess emails or buy data.

Need more? The [Website Contact Finder - Emails, Phones & Socials](https://apify.com/tidybytetools/website-contact-finder?utm_source=github&utm_medium=readme&utm_campaign=contact-finder-lite) actor on Apify scans whole lists of websites at once, checks up to 20 pages per site, finds 9 social networks (YouTube, TikTok, GitHub and more), and works from the Apify API, n8n, Make and MCP.

## Tests

```
python -m unittest discover -s tests -v
```

## Links

- [Apify cloud version](https://apify.com/tidybytetools/website-contact-finder?utm_source=github&utm_medium=readme&utm_campaign=contact-finder-lite)
- [Tidy Byte Tools](https://tidybytetools.com/?utm_source=github&utm_medium=readme&utm_campaign=contact-finder-lite): more free and paid developer tools

Made by Tidy Byte Tools. If this helped, a star helps others find it.
