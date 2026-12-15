# Python virtual environments without the pain

I used to install everything globally and then wonder why two projects fought over one version of requests.

## The three commands

Run `python -m venv .venv` in the project folder, activate it, then install with pip as usual. The folder sits next to your code and you can delete it any time without hurting anything.

## Things that trip people up

Forgetting to activate is the most common slip, and your shell prompt usually shows the venv name when it's on. Also add `.venv/` to .gitignore, because committing it makes the repo huge.
